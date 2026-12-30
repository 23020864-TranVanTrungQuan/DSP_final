/* main.c - ECG HIL cho NUCLEO-F411RE (HCLK 84 MHz, USART2 115200 8N1)
 * Cần: ecg_detect.c (Core/Src); ecg_detect.h, ecg_coeffs.h, ecg_biquad.h (Core/Inc)
 */
#include "main.h"

/* USER CODE BEGIN Includes */
#include "ecg_biquad.h"
#include "ecg_detect.h"
#include "ecg_coeffs.h"
#include <string.h>
/* USER CODE END Includes */

/* USER CODE BEGIN PD */
#define MAX_FRAME_LEN   512
#define MAX_PEAKS       32
/* USER CODE END PD */

UART_HandleTypeDef huart2;

/* USER CODE BEGIN PV */
static float32_t rx_samples[MAX_FRAME_LEN];
static float32_t filt_samples[MAX_FRAME_LEN];
static uint32_t  peak_buf[MAX_PEAKS];
static ecg_det_t detector;
static arm_biquad_casd_df1_inst_f32 f_hp, f_lp, f_notch;
static float32_t st_hp[4], st_lp[8], st_notch[4];
static uint8_t hdr[7], resp[10];
/* USER CODE END PV */

void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_USART2_UART_Init(void);

/* USER CODE BEGIN 0 */
static void reset_dsp(void)
{
    arm_biquad_cascade_df1_init_f32(&f_hp, 1, ecg_hp_coeffs, st_hp);
    arm_biquad_cascade_df1_init_f32(&f_lp, 2, ecg_lp_coeffs, st_lp);
    arm_biquad_cascade_df1_init_f32(&f_notch, 1, ecg_notch_coeffs, st_notch);
    ecg_det_reset(&detector);
}

static void DWT_Init(void)
{
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}
/* USER CODE END 0 */

int main(void)
{
    HAL_Init();
    SystemClock_Config();
    MX_GPIO_Init();
    MX_USART2_UART_Init();

    /* USER CODE BEGIN 2 */
    DWT_Init();
    reset_dsp();
    /* USER CODE END 2 */

    /* USER CODE BEGIN WHILE */
    while (1)
    {
        /* USER CODE END WHILE */

        /* USER CODE BEGIN 3 */
        if (HAL_UART_Receive(&huart2, &hdr[0], 1, 500) != HAL_OK || hdr[0] != 'E') continue;
        if (HAL_UART_Receive(&huart2, &hdr[1], 6, 500) != HAL_OK) continue;
        if (memcmp(hdr, "ECG2", 4) != 0) continue;

        uint16_t n = 0;
        memcpy(&n, &hdr[4], 2);
        uint8_t flags = hdr[6];
        if (n == 0 || n > MAX_FRAME_LEN) continue;
        if (HAL_UART_Receive(&huart2, (uint8_t *)rx_samples, (uint16_t)(n * 4), 2000) != HAL_OK) continue;

        HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_5);
        if (flags & 0x40) reset_dsp();

        uint32_t t0 = DWT->CYCCNT;

        memcpy(filt_samples, rx_samples, n * sizeof(float32_t));
        if (flags & 0x01) arm_biquad_cascade_df1_f32(&f_hp, filt_samples, filt_samples, n);
        if (flags & 0x02) arm_biquad_cascade_df1_f32(&f_lp, filt_samples, filt_samples, n);
        if (flags & 0x04) arm_biquad_cascade_df1_f32(&f_notch, filt_samples, filt_samples, n);

        uint16_t k = 0;
        for (uint16_t i = 0; i < n; i++)
            k += ecg_det_push(&detector, filt_samples[i], &peak_buf[k], (uint16_t)(MAX_PEAKS - k));
        if (flags & 0x80)
            k += ecg_det_flush(&detector, &peak_buf[k], (uint16_t)(MAX_PEAKS - k));

        uint32_t exec_us = (DWT->CYCCNT - t0) / (SystemCoreClock / 1000000U);

        memcpy(&resp[0], "RES2", 4);
        memcpy(&resp[4], &n, 2);
        memcpy(&resp[6], &exec_us, 4);
        HAL_UART_Transmit(&huart2, resp, 10, 1000);
        HAL_UART_Transmit(&huart2, (uint8_t *)filt_samples, (uint16_t)(n * 4), 2000);
        HAL_UART_Transmit(&huart2, (uint8_t *)&k, 2, 500);
        if (k > 0) HAL_UART_Transmit(&huart2, (uint8_t *)peak_buf, (uint16_t)(k * 4), 1000);
    }
    /* USER CODE END 3 */
}

void SystemClock_Config(void)
{
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};

    __HAL_RCC_PWR_CLK_ENABLE();
    __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE2);

    /* HSI 16 MHz / 16 * 336 / 4 = 84 MHz */
    osc.OscillatorType = RCC_OSCILLATORTYPE_HSI;
    osc.HSIState = RCC_HSI_ON;
    osc.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
    osc.PLL.PLLState = RCC_PLL_ON;
    osc.PLL.PLLSource = RCC_PLLSOURCE_HSI;
    osc.PLL.PLLM = 16;
    osc.PLL.PLLN = 336;
    osc.PLL.PLLP = RCC_PLLP_DIV4;
    osc.PLL.PLLQ = 7;
    if (HAL_RCC_OscConfig(&osc) != HAL_OK) Error_Handler();

    clk.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    clk.AHBCLKDivider = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV2;
    clk.APB2CLKDivider = RCC_HCLK_DIV1;
    if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_2) != HAL_OK) Error_Handler();
}

static void MX_USART2_UART_Init(void)
{
    huart2.Instance = USART2;
    huart2.Init.BaudRate = 115200;
    huart2.Init.WordLength = UART_WORDLENGTH_8B;
    huart2.Init.StopBits = UART_STOPBITS_1;
    huart2.Init.Parity = UART_PARITY_NONE;
    huart2.Init.Mode = UART_MODE_TX_RX;
    huart2.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    huart2.Init.OverSampling = UART_OVERSAMPLING_16;
    if (HAL_UART_Init(&huart2) != HAL_OK) Error_Handler();
}

static void MX_GPIO_Init(void)
{
    GPIO_InitTypeDef gpio = {0};

    __HAL_RCC_GPIOA_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_RESET);
    gpio.Pin = GPIO_PIN_5;                 /* LED LD2 */
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &gpio);
}

void Error_Handler(void)
{
    __disable_irq();
    while (1)
    {
    }
}
