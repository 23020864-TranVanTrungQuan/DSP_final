/* Bộ lọc biquad Direct Form I viết bằng C thuần, dùng thay arm_math.h.
 * Cùng tên hàm và cùng định dạng hệ số với CMSIS-DSP: {b0, b1, b2, -a1, -a2} mỗi tầng;
 * trạng thái: {x[n-1], x[n-2], y[n-1], y[n-2]} mỗi tầng. */
#ifndef ECG_BIQUAD_H
#define ECG_BIQUAD_H
#include <stdint.h>
#include <string.h>

typedef float float32_t;

typedef struct {
    uint32_t numStages;
    float32_t *pState;
    const float32_t *pCoeffs;
} arm_biquad_casd_df1_inst_f32;

static inline void arm_biquad_cascade_df1_init_f32(arm_biquad_casd_df1_inst_f32 *S, uint8_t stages,
                                                   const float32_t *coeffs, float32_t *state)
{
    S->numStages = stages;
    S->pCoeffs = coeffs;
    S->pState = state;
    memset(state, 0, 4u * stages * sizeof(float32_t));
}

static inline void arm_biquad_cascade_df1_f32(const arm_biquad_casd_df1_inst_f32 *S, const float32_t *src,
                                              float32_t *dst, uint32_t n)
{
    for (uint32_t s = 0; s < S->numStages; s++) {
        const float32_t *c = &S->pCoeffs[5u * s];
        float32_t *z = &S->pState[4u * s];
        const float32_t *in = (s == 0) ? src : dst;
        for (uint32_t i = 0; i < n; i++) {
            float32_t x = in[i];
            float32_t y = c[0] * x + c[1] * z[0] + c[2] * z[1] + c[3] * z[2] + c[4] * z[3];
            z[1] = z[0]; z[0] = x;
            z[3] = z[2]; z[2] = y;
            dst[i] = y;
        }
    }
}
#endif
