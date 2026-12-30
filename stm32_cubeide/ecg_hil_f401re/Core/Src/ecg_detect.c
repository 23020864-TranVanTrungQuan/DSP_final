#include "ecg_detect.h"
#include "ecg_coeffs.h"
#include <math.h>
#include <string.h>

void ecg_det_reset(ecg_det_t *d) { memset(d, 0, sizeof(*d)); }

static void emit(ecg_det_t *d, uint32_t r, uint32_t *out, uint16_t *k, uint16_t cap)
{
    if (d->has_last) {
        if (r < d->last_r + DET_REFRAC) return;
        d->rr[d->rr_pos] = r - d->last_r;
        d->rr_pos = (uint8_t)((d->rr_pos + 1) % 8);
        if (d->n_rr < 8) d->n_rr++;
    }
    d->last_r = r;
    d->has_last = 1;
    d->has_missed = 0;
    if (*k < cap) out[(*k)++] = r;
}

static float threshold(const ecg_det_t *d) { return d->npki + 0.25f * (d->spki - d->npki); }

static void judge(ecg_det_t *d, det_cand_t c, uint32_t *out, uint16_t *k, uint16_t cap)
{
    if (c.val >= threshold(d)) {
        float v = (c.val > 3.0f * d->spki) ? 3.0f * d->spki : c.val;  /* chặn xung nhiễu */
        d->spki = 0.125f * v + 0.875f * d->spki;
        emit(d, c.r, out, k, cap);
    } else {
        d->npki = 0.125f * c.val + 0.875f * d->npki;
        if (!d->has_missed || c.val > d->missed.val) { d->missed = c; d->has_missed = 1; }
    }
}

static void finish_learning(ecg_det_t *d, uint32_t *out, uint16_t *k, uint16_t cap)
{
    float v[DET_MAXLEARN];
    uint8_t m = d->n_learn;
    d->learned = 1;
    if (m == 0) return;
    for (uint8_t i = 0; i < m; i++) {           /* sắp xếp chèn để lấy giá trị lớn */
        float x = d->learn[i].val;
        int j = i - 1;
        while (j >= 0 && v[j] > x) { v[j + 1] = v[j]; j--; }
        v[j + 1] = x;
    }
    d->spki = v[(3 * (m - 1)) / 4];             /* phân vị 75: bền với 1 xung lớn */
    d->npki = 0.0f;
    for (uint8_t i = 0; i < m; i++) judge(d, d->learn[i], out, k, cap);
}

static void close_candidate(ecg_det_t *d, uint32_t *out, uint16_t *k, uint16_t cap)
{
    d->has_cand = 0;
    if (d->learned) judge(d, d->cand, out, k, cap);
    else if (d->n_learn < DET_MAXLEARN) d->learn[d->n_learn++] = d->cand;
}

uint16_t ecg_det_push(ecg_det_t *d, float x, uint32_t *out, uint16_t cap)
{
    uint16_t k = 0;
    d->hist[d->n % DET_HIST] = x;

    float y = x;
    for (int s = 0; s < 2; s++) {               /* biquad DF2 chuyển vị */
        const float *c = &ecg_bp_coeffs[5 * s];
        float o = c[0] * y + d->z[s][0];
        d->z[s][0] = c[1] * y + c[3] * o + d->z[s][1];
        d->z[s][1] = c[2] * y + c[4] * o;
        y = o;
    }
    float diff = y - d->prev_bp;
    d->prev_bp = y;
    uint32_t sq_idx = d->n % DET_MWI;
    float sq_new = diff * diff;
    d->sq_sum += sq_new - d->sq[sq_idx];
    d->sq[sq_idx] = sq_new;
    /* tái đồng bộ mỗi chu kỳ DET_MWI để triệt tiêu sai số trôi dấu phẩy động float32 */
    if (sq_idx == DET_MWI - 1) {
        float exact = 0.0f;
        for (int i = 0; i < DET_MWI; i++) exact += d->sq[i];
        d->sq_sum = exact;
    }
    float mwi = (d->sq_sum > 0.0f ? d->sq_sum : 0.0f) / (float)DET_MWI;

    /* đỉnh ứng viên = cực đại MWI, chốt khi qua thời gian trơ mà không có đỉnh lớn hơn */
    if (mwi > d->prev_mwi && (!d->has_cand || mwi > d->cand.val)) {
        uint32_t lo = (d->n > DET_SEARCH) ? d->n - DET_SEARCH : 0;
        uint32_t hi_i = lo, lo_i = lo;
        for (uint32_t i = lo + 1; i <= d->n; i++) {
            if (d->hist[i % DET_HIST] > d->hist[hi_i % DET_HIST]) hi_i = i;
            if (d->hist[i % DET_HIST] < d->hist[lo_i % DET_HIST]) lo_i = i;
        }
        /* ưu tiên đỉnh dương, chỉ lấy đỉnh âm khi nó trội hẳn */
        uint32_t best = (fabsf(d->hist[lo_i % DET_HIST]) > 1.25f * fabsf(d->hist[hi_i % DET_HIST])) ? lo_i : hi_i;
        d->cand.val = mwi;
        d->cand.r = best;
        d->cand_at = d->n;
        d->has_cand = 1;
    }
    d->prev_mwi = mwi;

    if (d->has_cand && d->n - d->cand_at >= DET_REFRAC) close_candidate(d, out, &k, cap);
    if (!d->learned && d->n + 1 >= DET_LEARN) finish_learning(d, out, &k, cap);

    /* search-back: quá 1.66 * RR trung bình mà chưa có nhịp */
    if (d->has_missed && d->n_rr >= 2) {
        uint32_t sum_rr = 0;
        for (uint8_t i = 0; i < d->n_rr; i++) sum_rr += d->rr[i];
        if ((float)(d->n - d->last_r) > 1.66f * (float)sum_rr / (float)d->n_rr) {
            if (d->missed.val >= 0.5f * threshold(d)) emit(d, d->missed.r, out, &k, cap);
            d->has_missed = 0;
        }
    }
    /* mất tín hiệu > 3 s: hạ dần ngưỡng */
    if (d->learned && d->has_last && d->n - d->last_r > 3 * DET_FS && d->n % DET_FS == 0)
        d->spki *= 0.5f;

    d->n++;
    return k;
}

uint16_t ecg_det_flush(ecg_det_t *d, uint32_t *out, uint16_t cap)
{
    uint16_t k = 0;
    if (d->has_cand) close_candidate(d, out, &k, cap);
    if (!d->learned) finish_learning(d, out, &k, cap);
    return k;
}
