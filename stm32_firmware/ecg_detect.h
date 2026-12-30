/* Phát hiện đỉnh R kiểu Pan-Tompkins, xử lý từng mẫu (streaming), fs = 360 Hz.
 * C thuần, không phụ thuộc HAL/CMSIS nên biên dịch và kiểm thử được trên PC. */
#ifndef ECG_DETECT_H
#define ECG_DETECT_H
#include <stdint.h>

#define DET_FS       360
#define DET_MWI      54    /* 150 ms */
#define DET_REFRAC   79    /* 220 ms */
#define DET_SEARCH   72    /* cửa sổ tìm R trước đỉnh MWI: 200 ms */
#define DET_LEARN    720   /* 2 s học ngưỡng */
#define DET_HIST     1024  /* bộ đệm tín hiệu đã lọc */
#define DET_MAXLEARN 16

typedef struct { float val; uint32_t r; } det_cand_t;

typedef struct {
    float z[2][2];                 /* trạng thái bandpass 5-15 Hz */
    float prev_bp, prev_mwi;
    float sq[DET_MWI];
    float sq_sum;                  /* tổng trượt O(1) cho cửa sổ MWI */
    float hist[DET_HIST];
    uint32_t n;
    det_cand_t cand, missed, learn[DET_MAXLEARN];
    uint32_t cand_at, last_r, rr[8];
    uint8_t has_cand, has_missed, n_learn, learned, n_rr, rr_pos, has_last;
    float spki, npki;
} ecg_det_t;

void     ecg_det_reset(ecg_det_t *d);
/* Đưa vào 1 mẫu đã lọc; ghi các chỉ số R mới (tuyệt đối) vào out, trả về số lượng. */
uint16_t ecg_det_push(ecg_det_t *d, float x, uint32_t *out, uint16_t cap);
uint16_t ecg_det_flush(ecg_det_t *d, uint32_t *out, uint16_t cap);
#endif
