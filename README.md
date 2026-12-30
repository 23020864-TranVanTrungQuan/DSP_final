# Đồ án cuối kì Lập trình DSP — Topic 4: Xử lý tín hiệu ECG & Phân loại bệnh lý tim (PC GUI + STM32F411RE HIL)

## 1. Tổng quan
Ứng dụng desktop (Python **CustomTkinter + Matplotlib**) kết hợp chế độ **Hardware-in-the-Loop (HIL)** trên kit **NUCLEO-F411RE** (Cortex-M4F 84 MHz, ARM CMSIS-DSP qua ST-LINK UART2) thực hiện trọn vẹn chuỗi xử lý tín hiệu điện tim (ECG):
1. **Khử nhiễu 3 tầng:** High-pass `0.5 Hz` (khử trôi đường nền) → Notch `50 Hz` (khử nhiễu lưới) → Low-pass `40 Hz` (khử nhiễu cơ EMG).
2. **Phát hiện đỉnh R:** Thuật toán **Pan–Tompkins cải tiến** (lọc thông dải 5–15 Hz, đạo hàm, bình phương, tích phân cửa sổ trượt 150 ms, ngưỡng thích nghi SPKI/NPKI 4 lớp chống nhiễu đột biến, Search-back `1.66 * RR`).
3. **Phân tích phổ (FFT) & Đặc trưng sinh lý:** BPM trung bình/min/max, khoảng RR, HRV (`SDNN`, `CV_RR`, `RMSSD`, `pNN50`), độ rộng phức bộ QRS, tương quan mẫu `r_QRS` và `r_P`.
4. **Kiểm định chất lượng (`NOISY`) & Phân loại 5 phân nhóm bệnh lý tim:**
   - `01_nhip_binh_thuong_NSR`: Nhịp xoang bình thường (**NSR**)
   - `02_nhip_cham_nhanh_BRADY_TACHY`: Nhịp chậm (**Bradycardia**) & Nhịp nhanh (**Tachycardia**)
   - `03_ngoai_tam_thu_that_PVC`: Ngoại tâm thu thất (**PVC**)
   - `04_rung_nhi_AFIB`: Rung nhĩ (**AFib**)
   - `05_ngoai_tam_thu_nhi_PAC`: Ngoại tâm thu nhĩ (**PAC**)
5. **Đối chiếu PC vs STM32F411RE:** So sánh sai số lọc (RMSE), độ khớp đỉnh R (%) và thời gian thực thi thực tế đo bằng `DWT->CYCCNT` (hoặc chế độ mô phỏng `float32` khi chưa cắm board).

## 2. Cấu trúc thư mục
```text
DSP_final/
├── run_app.py                                    # Điểm chạy ứng dụng Desktop GUI
├── requirements.txt                              # Danh sách thư viện Python cần thiết
├── BaoCao_CuoiKi_DSP_ECG_STM32_...pdf / .docx    # Báo cáo cuối kì hoàn chỉnh
├── app/
│   ├── data_loader.py                            # Đọc linh hoạt .csv, .txt, .mat
│   ├── dsp_pipeline.py                           # Khử nhiễu, Pan-Tompkins, FFT, SQI, phân loại 5 bệnh
│   ├── stm32_bridge.py                           # Giao tiếp UART2 STM32F411RE + mô phỏng float32
│   └── gui.py                                    # Giao diện CustomTkinter + Matplotlib (chọn theo 5 nhóm bệnh)
├── data/
│   ├── 00_data_mau/                              # 6 bản ghi mẫu tổng hợp + 3 bản ghi MIT-BIH Noise Stress Test
│   ├── 01_nhip_binh_thuong_NSR/                  # 5 bản ghi MIT-BIH thực tế (100, 103, 112, 115, 122)
│   ├── 02_nhip_cham_nhanh_BRADY_TACHY/           # 5 bản ghi MIT-BIH thực tế (117, 123, 231, 213, 215)
│   ├── 03_ngoai_tam_thu_that_PVC/                # 5 bản ghi MIT-BIH thực tế (106, 119, 200, 208, 233)
│   ├── 04_rung_nhi_AFIB/                         # 5 bản ghi MIT-BIH thực tế (201, 202, 210, 219, 221)
│   └── 05_ngoai_tam_thu_nhi_PAC/                 # 4 bản ghi MIT-BIH (118, 209, 220, 222) + A00027 (.mat)
├── stm32_firmware/                               # Mã nguồn C/H & hướng dẫn nạp (SETUP_STM32.md)
├── stm32_cubeide/ecg_hil_f401re/                 # Project STM32CubeIDE cho NUCLEO-F411RE
├── scripts/
│   ├── organize_and_extract_mitdb.py             # Trích xuất & phân nhóm 24 bản ghi từ MIT-BIH
│   ├── export_report_docx.py                     # Sinh hình 300 DPI & xuất báo cáo Word (.docx)
│   └── test_stm32.py                             # Kiểm tra nhanh kết nối phần cứng UART
├── tests/
│   └── test_all.py                               # Bộ kiểm thử hồi quy tự động
└── results/                                      # Các bảng CSV kết quả & hình vẽ 300 DPI
```

## 3. Cách cài đặt & chạy nhanh
```bash
git clone https://github.com/23020864-TranVanTrungQuan/DSP_final.git
cd DSP_final
pip install -r requirements.txt
python run_app.py
```

Chạy kiểm thử tự động:
```bash
python tests/test_all.py
```
