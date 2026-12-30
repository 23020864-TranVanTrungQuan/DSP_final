/* USER CODE BEGIN Header */
/**
 ******************************************************************************
 * @file    : main_ecg_hil.c
 * @brief   : STM32F401RE Nucleo ECG DSP Hardware-in-the-Loop (HIL) Firmware
 *            - Receives raw ECG frames over USART2 (ST-LINK VCP, 115200 bps)
 *            - Applies CMSIS-DSP Biquad Cascade DF1 IIR Filter (Bandpass 0.5-40 Hz + Notch 50 Hz)
 *            - Runs real-time Pan-Tompkins R-peak detection
 *            - Measures exact execution time via ARM DWT->CYCCNT @ 84 MHz
 *            - Sends filtered samples, R-peak indices, and timing back to PC GUI
 *
 * Compatible with NUCLEO-F401RE + ARM.CMSIS-DSP (same .ioc setup as Lab 1-5).
 ******************************************************************************
 */
/* USER CODE END Header */

#include "main.h"
#include "arm_math.h"
#include <string.h>
#include <math.h>

#define MAX_FRAME_LEN   512
#define NUM_BIQUAD_STG  3      /* Stage 1: HP 0.5Hz, Stage 2: LP 40Hz, Stage 3: Notch 50Hz @ 360Hz */
#define CORE_CLOCK_MHZ  84U

UART_HandleTypeDef huart2;

/* Buffers in SRAM (~10 KB total, easily fits in 96 KB SRAM of STM32F401RE) */
static float32_t rx_samples[MAX_FRAME_LEN];
static float32_t filt_samples[MAX_FRAME_LEN];
static float32_t mwi_buf[MAX_FRAME_LEN];
static uint16_t  r_peak_buf[64];

/* CMSIS-DSP Biquad DF1 coefficients for fs = 360 Hz:
 * Format per stage: {b0, b1, b2, -a1, -a2}  (note CMSIS negates a1, a2!)
 * Pre-computed via scipy.signal.butter + scipy.signal.iirnotch @ 360 Hz.
 */
static const float32_t biquad_coeffs_360hz[5 * NUM_BIQUAD_STG] = {
    /* Stage 1: 2nd-order High-Pass 0.5 Hz (Baseline wander removal) */
     0.9938443f, -1.9876886f,  0.9938443f,  1.9876506f, -0.9877265f,
    /* Stage 2: 2nd-order Low-Pass 40 Hz (EMG / high-frequency removal) */
     0.0802300f,  0.1604600f,  0.0802300f,  1.0222193f, -0.3431393f,
    /* Stage 3: 2nd-order Notch 50 Hz, Q = 30 (Powerline interference removal) */
     0.9856625f, -1.2671150f,  0.9856625f,  1.2671150f, -0.9713250f
};

static float32_t biquad_state[4 * NUM_BIQUAD_STG];
static arm_biquad_casd_df1_inst_f32 biquad_inst;

/* DWT Cycle Counter for microsecond-accurate benchmarking */
static void DWT_Init(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

/* Lightweight Pan-Tompkins R-peak detector on a filtered float32 frame */
static uint16_t detect_r_peaks_f32(const float32_t *sig, uint16_t n, float32_t fs, uint16_t *out_peaks)
{
    if (n < 16) return 0;

    /* 1. Derivative + Squaring */
    for (uint16_t i = 0; i < n; i++)
    {
        float32_t d = (i == 0) ? 0.0f : (sig[i] - sig[i - 1]);
        mwi_buf[i] = d * d;
    }

    /* 2. Moving Window Integration (~120 ms) */
    uint16_t win = (uint16_t)(0.12f * fs);
    if (win < 4) win = 4;
    if (win > 64) win = 64;

    float32_t running = 0.0f;
    float32_t max_mwi = 0.0f;
    for (uint16_t i = 0; i < n; i++)
    {
        running += mwi_buf[i];
        if (i >= win) running -= mwi_buf[i - win];
        float32_t val = running / (float32_t)win;
        mwi_buf[i] = val;
        if (val > max_mwi) max_mwi = val;
    }

    /* 3. Adaptive threshold + 220 ms refractory period */
    float32_t thresh = 0.25f * max_mwi;
    uint16_t min_dist = (uint16_t)(0.22f * fs);
    uint16_t pk_count = 0;
    int32_t last_pk = -(int32_t)min_dist;

    for (uint16_t i = 2; i < n - 2 && pk_count < 64; i++)
    {
        if (mwi_buf[i] > thresh && mwi_buf[i] >= mwi_buf[i - 1] && mwi_buf[i] >= mwi_buf[i + 1])
        {
            if ((int32_t)i - last_pk >= (int32_t)min_dist)
            {
                /* Refine to local R-peak on filtered signal (+/- 25 samples) */
                uint16_t start = (i > 25) ? (i - 25) : 0;
                uint16_t end   = (i + 25 < n) ? (i + 25) : (n - 1);
                uint16_t best_idx = start;
                float32_t best_val = fabsf(sig[start]);
                for (uint16_t j = start + 1; j <= end; j++)
                {
                    float32_t av = fabsf(sig[j]);
                    if (av > best_val)
                    {
                        best_val = av;
                        best_idx = j;
                    }
                }
                out_peaks[pk_count++] = best_idx;
                last_pk = (int32_t)best_idx;
            }
        }
    }
    return pk_count;
}

/* Helper to read exact number of bytes over UART2 */
static HAL_StatusTypeDef uart_read_exact(uint8_t *buf, uint16_t len, uint32_t timeout_ms)
{
    return HAL_UART_Receive(&huart2, buf, len, timeout_ms);
}

void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_USART2_UART_Init(void);

int main(void)
{
    HAL_Init();
    SystemClock_Config();
    MX_GPIO_Init();
    MX_USART2_UART_Init();
    DWT_Init();

    arm_biquad_cascade_df1_init_f32(&biquad_inst, NUM_BIQUAD_STG, biquad_coeffs_360hz, biquad_state);

    uint8_t hdr[10];
    uint8_t resp_hdr[10];

    while (1)
    {
        /* Wait for 4-byte sync header "ECG1" */
        if (uart_read_exact(&hdr[0], 1, 500) != HAL_OK) continue;
        if (hdr[0] != 'E') continue;
        if (uart_read_exact(&hdr[1], 9, 500) != HAL_OK) continue;
        if (memcmp(hdr, "ECG1", 4) != 0) continue;

        uint16_t n_samples = 0;
        float32_t fs = 360.0f;
        memcpy(&n_samples, &hdr[4], 2);
        memcpy(&fs, &hdr[6], 4);
        if (n_samples == 0 || n_samples > MAX_FRAME_LEN) continue;

        if (uart_read_exact((uint8_t *)rx_samples, (uint16_t)(n_samples * 4), 2000) != HAL_OK)
            continue;

        /* Toggle LD2 (PA5) to visually indicate live ECG frame processing */
        HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_5);

        /* Benchmark CMSIS-DSP Filtering + Pan-Tompkins R-Peak Detection */
        uint32_t t0 = DWT->CYCCNT;

        float32_t mean_val = 0.0f;
        arm_mean_f32(rx_samples, n_samples, &mean_val);
        for (uint16_t i = 0; i < n_samples; i++) rx_samples[i] -= mean_val;

        arm_biquad_cascade_df1_f32(&biquad_inst, rx_samples, filt_samples, n_samples);
        uint16_t n_peaks = detect_r_peaks_f32(filt_samples, n_samples, fs, r_peak_buf);

        uint32_t cycles = DWT->CYCCNT - t0;
        uint32_t exec_us = cycles / CORE_CLOCK_MHZ;

        /* Send response: "RES1" + n_samples (u16) + exec_us (u32) + filt_samples + n_peaks (u16) + peaks */
        memcpy(&resp_hdr[0], "RES1", 4);
        memcpy(&resp_hdr[4], &n_samples, 2);
        memcpy(&resp_hdr[6], &exec_us, 4);

        HAL_UART_Transmit(&huart2, resp_hdr, 10, 1000);
        HAL_UART_Transmit(&huart2, (uint8_t *)filt_samples, (uint16_t)(n_samples * 4), 2000);
        HAL_UART_Transmit(&huart2, (uint8_t *)&n_peaks, 2, 500);
        if (n_peaks > 0)
        {
            HAL_UART_Transmit(&huart2, (uint8_t *)r_peak_buf, (uint16_t)(n_peaks * 2), 1000);
        }
    }
}
