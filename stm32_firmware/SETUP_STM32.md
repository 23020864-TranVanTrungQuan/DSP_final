# Nạp firmware ECG HIL lên NUCLEO-F411RE

Cách nhanh: trong STM32CubeIDE chọn **File → Open Projects from File System** và mở
`stm32_cubeide/ecg_hil_f401re` (tên project còn chữ f401re nhưng đã cấu hình cho F411RE),
rồi **Build → Run**.

Tạo project mới:
1. Board Selector → NUCLEO-F411RE, khởi tạo ngoại vi mặc định.
2. Bật USART2 Asynchronous 115200 8N1 (PA2, PA3), HCLK 84 MHz, PA5 là output.
3. Chép `main.c`, `ecg_detect.c` vào `Core/Src`; `ecg_detect.h`, `ecg_coeffs.h`,
   `ecg_biquad.h` vào `Core/Inc`. Không cần cài CMSIS-DSP.
4. Build, Run. Mở app, bấm ↻, chọn cổng STLink Virtual COM Port, bấm **Chạy & So sánh với STM32**.

Kiểm tra nhanh khi app báo không phản hồi: tắt app rồi chạy `python scripts/test_stm32.py COM3`.
