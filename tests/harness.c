/* Đọc float32 từ stdin, in chỉ số đỉnh R. Dùng cho tests/test_all.py */
#include <stdio.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
#include "ecg_detect.h"
int main(void)
{
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
#endif
    static ecg_det_t d; float x; uint32_t out[64];
    ecg_det_reset(&d);
    while (fread(&x, 4, 1, stdin) == 1) {
        uint16_t k = ecg_det_push(&d, x, out, 64);
        for (uint16_t i = 0; i < k; i++) printf("%u\n", (unsigned)out[i]);
    }
    uint16_t k = ecg_det_flush(&d, out, 64);
    for (uint16_t i = 0; i < k; i++) printf("%u\n", (unsigned)out[i]);
    return 0;
}
