# ĐỀ CƯƠNG BÁO CÁO & THUYẾT TRÌNH CUỐI KÌ — LẬP TRÌNH DSP (TOPIC 4: ECG)

**Tên đề tài gợi ý:** *Xây dựng hệ thống xử lý tín hiệu điện tim (ECG), phát hiện đỉnh R và phân loại bệnh lý tim mạch tích hợp giao diện PC và vi điều khiển STM32F411RE*

---

## Cấu trúc báo cáo

### Phần 1: Tổng quan bài toán & Cơ sở lý thuyết ECG
1. **Cấu trúc sinh lý tín hiệu ECG:** Sóng P (khử cực nhĩ), phức bộ QRS (khử cực thất, 80–110 ms), sóng T (tái cực thất), khoảng RR và công thức BPM = 60 / RR.
2. **Các nguồn nhiễu đặc trưng trong ECG:**
   - Trôi đường nền (Baseline Wander, < 0.5 Hz) do hô hấp / tiếp xúc điện cực.
   - Nhiễu lưới điện (Powerline Interference, 50/60 Hz).
   - Nhiễu cơ (EMG) và nhiễu cao tần (> 40 Hz).
3. **Phân biệt 5 nhóm bệnh lý tim được lựa chọn**:

| Loại | Nhịp tim | Khoảng RR | Sóng P (sinh lý) | QRS | Luật trong app |
|---|---|---|---|---|---|
| NSR | 60–100 | đều | có, trước mỗi QRS | hẹp | không rơi vào các luật dưới |
| Nhịp chậm | < 60 | đều | tùy nguồn gốc | thường hẹp | BPM < 60 |
| Nhịp nhanh | > 100 | đều | tùy nguồn gốc | thường hẹp | BPM > 100 |
| PVC | bất kỳ | sớm, thường có nghỉ bù | không đi trước nhịp sớm | rộng, dị dạng | nhịp sớm và rộng so với nhịp nền |
| PAC | bất kỳ | sớm | khác hình dạng | thường hẹp | RR < 0.82 trung vị, không rộng |
| AFib | thay đổi | không đều hoàn toàn | mất, có sóng f | thường hẹp | CV_RR > 0.16, RMSSD > 85 ms, pNN50 > 50% |

Ứng dụng **không** phát hiện sóng P. Hình minh họa nên lấy từ các file `mit_*` (dữ liệu thật); 6 file `01`–`06` là tín hiệu tổng hợp.

### Phần 2: Thiết kế hệ thống & Thuật toán DSP
1. **Kiến trúc tổng thể:** Sơ đồ khối 2 nhánh song song — PC (Python/SciPy + CustomTkinter GUI) và STM32F411RE Nucleo (Cortex-M4F 84 MHz, bộ lọc biquad IIR viết bằng C, UART2 HIL).
2. **Khử nhiễu 3 tầng:** Đáp ứng tần số & hàm truyền của High-pass Butterworth bậc 2 (0.5 Hz), Notch IIR (50 Hz, Q=30), Low-pass Butterworth bậc 4 (40 Hz). So sánh lọc không lệch pha (`sosfiltfilt` trên PC) và lọc nhân quả thời gian thực (`arm_biquad_cascade_df1_f32` trên STM32).
3. **Thuật toán Pan-Tompkins:** Giải thích từng bước (Bandpass 5–15 Hz → Đạo hàm → Bình phương → Tích phân cửa sổ trượt 150 ms → Ngưỡng thích nghi SPKI/NPKI có chặn xung nhiễu và search-back → Tinh chỉnh đỉnh R).
4. **Luật trích xuất đặc trưng & phân loại 5 bệnh:** Trình bày sơ đồ cây quyết định dựa trên BPM, CV_RR, RMSSD, pNN50, độ rộng QRS (tỷ lệ năng lượng 4–10 Hz chỉ hiển thị tham khảo).

### Phần 3: Triển khai trên STM32F411RE & Giao diện GUI
1. **Triển khai phần cứng nhúng (STM32F411RE):**
   - Tận dụng FPU phần cứng (`FPv4-SP-D16`), bộ lọc biquad Direct Form I viết bằng C (`ecg_biquad.h`), Pan-Tompkins streaming (`ecg_detect.c`), bộ đếm chu kỳ `DWT->CYCCNT` đo thời gian thực thi chính xác tới µs.
   - Giao thức khung nhị phân UART2 (`115200 bps`, header `"ECG1"` / `"RES1"`).
   - Phân tích bộ nhớ: ~10 KB SRAM / 96 KB SRAM (chiếm ~10%).
2. **Ứng dụng PC GUI (CustomTkinter + Matplotlib):**
   - Chụp ảnh màn hình GUI nạp từng loại file (`.csv`, `.mat`), bật/tắt bộ lọc, xem phổ FFT trước/sau lọc, xem kết quả chẩn đoán và bảng đối chiếu PC vs STM32.

### Phần 4: Thực nghiệm, Đánh giá định lượng & Nhận xét
1. **Thí nghiệm 1 — Đánh giá khử nhiễu & phát hiện đỉnh R trên MIT-BIH Noise Stress Test (`118e00`, `118e12`, `118e24`):** Bảng tổng hợp `SNR`, `TP`, `FP`, `FN`, `Sensitivity (%)`, `PPV (%)`, `F1 (%)` ở các mức nhiễu khác nhau.
2. **Thí nghiệm 2 — Phân loại 5 nhóm bệnh lý & file thực (`A00027_AtrialPremature.mat`):** Minh họa dạng sóng + phổ FFT + bảng thông số đặc trưng (BPM, RMSSD, QRS width) của từng bệnh.
3. **Thí nghiệm 3 — Đối chiếu PC (float64) vs STM32F411RE (float32):** Bảng so sánh độ khớp đỉnh R, sai số RMSE, thời gian xử lý (ms/khung).
4. **Hạn chế & Hướng phát triển:** Bổ sung cảm biến AD8232 đo thời gian thực, áp dụng mô hình TinyML (1D-CNN lượng tử hóa int8 bằng X-CUBE-AI) trực tiếp trên STM32.

---

## Số liệu đã đo (đưa vào chương kết quả)

**Chạy trên NUCLEO-F411RE, 84 MHz, bản Debug (-O0).** Thời gian không gồm truyền UART.

| File | Thời gian xử lý (ms) | Khớp đỉnh R với PC | RMSE |
|---|---|---|---|
| mit_100_N | 534,47 | 100% | 0,0465 |
| mit_106_V | 495,97 | 100% | 0,1655 |
| mit_209_A | 526,32 | 100% | 0,0502 |
| 118e24 | 1997,52 | 100% | 0,1479 |
| 118e12 | 2021,21 | 98,2% | 0,2898 |
| 118e00 | 1970,98 | 96,2% | 1,0150 |

RMSE đo trước khi đổi cách đệm mép của bộ lọc trên PC; chạy lại để cập nhật.

**Phát hiện đỉnh R trên PC:** xem `results/danh_gia_dinh_R.csv` (F1 99,28% trên các file mit_*, báo cáo 118e* riêng).

**Phân loại cả đoạn trên 7 bản ghi chưa dùng khi chỉnh luật:** phiên bản trước đạt 16/21
(`results/kiem_tra_truoc_khi_sua.csv`). Phiên bản hiện tại: chạy
`python scripts/evaluate_new_records.py --chua-xem` rồi ghi số vào đây.

**Giới hạn:** không định vị sóng P (chỉ so đoạn trước R khi xét rung nhĩ); PAC còn yếu;
tín hiệu nhiễu rất nặng (118e00) cho kết quả không tin cậy; STM32 chỉ lọc và phát hiện R,
phân loại bệnh chạy trên PC; nhiễu lưới của MIT-BIH là 60 Hz.
