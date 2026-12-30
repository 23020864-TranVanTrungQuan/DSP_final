# BÁO CÁO ĐỒ ÁN CUỐI KÌ MÔN LẬP TRÌNH DSP

**ĐẠI HỌC QUỐC GIA HÀ NỘI — TRƯỜNG ĐẠI HỌC CÔNG NGHỆ**
- **Đề tài (Topic 4):** Xây dựng hệ thống xử lý tín hiệu điện tim (ECG), phát hiện đỉnh R và phân loại bệnh lý tim mạch tích hợp giao diện PC và vi điều khiển STM32F411RE
- **Môn học:** Lập trình DSP
- **Giảng viên hướng dẫn:** TS. Nguyễn Hồng Thịnh — ThS. Lê Quốc Anh
- **Sinh viên thực hiện:** Trần Văn Trung Quân — **MSSV:** 23020864 — **Ngành:** Kỹ thuật máy tính

---

## PHẦN 1: CƠ SỞ LÝ THUYẾT

### 1.1. Tín hiệu điện tim (ECG) và ý nghĩa sinh lý
Điện tâm đồ (*Electrocardiogram — ECG*) là tín hiệu điện sinh học ghi lại biến thiên điện thế trên bề mặt cơ thể do quá trình khử cực và tái cực của cơ tim trong mỗi chu chuyển tim. Một chu kỳ ECG điển hình gồm ba thành phần sóng chính:
- **Sóng P:** biểu diễn quá trình khử cực tâm nhĩ (biên độ nhỏ 0,1–0,25 mV, kéo dài 80–110 ms, năng lượng tần số thấp).
- **Phức bộ QRS:** biểu diễn quá trình khử cực tâm thất. Đây là thành phần có biên độ lớn nhất (1–2 mV) và sườn dốc cao nhất, thời gian bình thường hẹp trong khoảng **60–110 ms** (dưới 120 ms), năng lượng tập trung mạnh ở dải **5–15 Hz**. Đỉnh **R** là mốc thời gian chuẩn để đo khoảng cách giữa hai nhịp liên tiếp ($RR$).
- **Sóng T:** biểu diễn quá trình tái cực tâm thất (dải tần thấp 1–7 Hz).

Từ chuỗi vị trí các đỉnh R $\{r_1, r_2, \dots, r_M\}$ lấy mẫu ở tần số $f_s$ (Hz), khoảng cách giữa hai nhịp tim liên tiếp và tần số nhịp tim trung bình (BPM — *Beats Per Minute*) được xác định bởi:

$$RR_i = \frac{r_{i+1} - r_i}{f_s} \text{ (s)}, \qquad \text{BPM} = \frac{60}{\overline{RR}}$$

Để mô tả đầy đủ hình thái sóng P–QRS–T phục vụ chẩn đoán lâm sàng, tần số lấy mẫu tiêu chuẩn của ECG thường nằm trong khoảng $f_s = 250 \div 360\text{ Hz}$ (chuẩn MIT-BIH Arrhythmia Database sử dụng $f_s = 360\text{ Hz}$, tương ứng tần số Nyquist $f_N = 180\text{ Hz}$, thỏa mãn định lý lấy mẫu Nyquist–Shannon đối với băng thông hữu ích $0,5 \div 40\text{ Hz}$ của ECG).

### 1.2. Các nguồn nhiễu đặc trưng trong tín hiệu ECG
Tín hiệu ECG thô thu nhận từ điện cực hoặc từ các bản ghi thực tế luôn bị suy giảm chất lượng bởi ba nhóm nhiễu chính:
1. **Trôi đường nền (*Baseline Wander*, $< 0,5\text{ Hz}$):** gây ra bởi chuyển động lồng ngực theo nhịp hô hấp ($0,15 \div 0,3\text{ Hz}$) và sự thay đổi trở kháng tiếp xúc da – điện cực, làm toàn bộ tín hiệu ECG bị uốn lượn chậm lên xuống, gây sai lệch ngưỡng phát hiện đỉnh.
2. **Nhiễu lưới điện (*Powerline Interference*, $50\text{ Hz}$ hoặc $60\text{ Hz}$):** do cảm ứng điện từ trường từ mạng điện xoay chiều, xuất hiện dưới dạng sóng hình sin tần số cố định chồng lên ECG.
3. **Nhiễu cơ (*Electromyogram — EMG*) và nhiễu cao tần ($> 40\text{ Hz}$):** sinh ra do hoạt động co cơ xương và nhiễu nhiệt linh kiện điện tử, có phổ tần rộng chồng lấp một phần lên dải cao tần của ECG.

### 1.3. Bộ lọc số IIR Biquad, lọc không lệch pha và phân tích phổ FFT
#### a) Cấu trúc bộ lọc IIR phân tầng bậc hai (Biquad / SOS)
Một bộ lọc số IIR bậc cao khi thực hiện trực tiếp dễ bị mất ổn định cực (*pole sensitivity*), đặc biệt khi tính toán bằng số thực dấu phẩy động 32-bit (`float32`) trên vi điều khiển. Do đó, hàm truyền tổng quát $H(z)$ được phân rã thành tích của $K$ tầng bậc hai nối tiếp (*Second-Order Sections — SOS / Biquad*):

$$H(z) = \prod_{k=1}^{K} \frac{b_{0k} + b_{1k} z^{-1} + b_{2k} z^{-2}}{1 + a_{1k} z^{-1} + a_{2k} z^{-2}}$$

Trong miền thời gian rời rạc, phương trình sai phân dạng trực tiếp I (*Direct Form I* — tương thích chuẩn thư viện `ARM CMSIS-DSP`) của mỗi tầng Biquad là:

$$y[n] = b_0 x[n] + b_1 x[n-1] + b_2 x[n-2] - a_1 y[n-1] - a_2 y[n-2]$$

- **Lọc nhân quả một chiều (*Causal IIR*):** tính $y[n]$ trực tiếp theo chiều thời gian tăng dần, phù hợp xử lý **thời gian thực** trên vi điều khiển nhưng gây độ trễ pha phi tuyến $\tau_g(\omega) = -\frac{d\phi(\omega)}{d\omega}$.
- **Lọc hai chiều không lệch pha (*Zero-phase forward-backward filtering* — `sosfiltfilt`):** lọc xuôi chuỗi tín hiệu rồi đảo ngược chuỗi để lọc lần thứ hai. Hàm truyền hiệu dụng trở thành $|H(e^{j\omega})|^2$ có **pha bằng 0 tại mọi tần số**, bảo toàn nguyên vẹn tính đối xứng của phức bộ QRS và đoạn ST khi xử lý ngoại tuyến (offline) trên PC.

#### b) Phân tích phổ biên độ bằng FFT cửa sổ Hanning
Để kiểm chứng hiệu quả khử nhiễu ở miền tần số và quan sát thành phần sóng rung nhĩ, tín hiệu $x[n]$ độ dài $N$ mẫu sau khi khử thành phần một chiều (DC) được nhân với cửa sổ Hanning $w[n] = 0,5\left(1 - \cos\frac{2\pi n}{N-1}\right)$ nhằm giảm rò rỉ phổ (*spectral leakage*), sau đó biến đổi Fourier rời rạc nhanh (Real FFT):

$$X[k] = \sum_{n=0}^{N-1} (x[n] - \bar{x}) w[n] e^{-j \frac{2\pi k n}{N}}, \qquad f_k = \frac{k \cdot f_s}{N}$$

### 1.4. Thuật toán phát hiện đỉnh R Pan–Tompkins và các chỉ số HRV
Thuật toán **Pan–Tompkins (1985)** khai thác đặc tính năng lượng và độ dốc lớn của phức bộ QRS thông qua chuỗi 5 bước biến đổi phi tuyến:
1. **Lọc thông dải $5 \div 15\text{ Hz}$:** suy giảm tối đa sóng P, sóng T, nhiễu cơ và trôi đường nền, chỉ giữ lại dải tần cực đại của QRS.
2. **Đạo hàm:** $d[n] = y_{bp}[n] - y_{bp}[n-1]$, làm nổi bật các sườn dốc đứng của sóng R và triệt tiêu các sóng biến thiên chậm.
3. **Bình phương:** $s[n] = d^2[n]$, chuyển toàn bộ tín hiệu sang cực tính dương và khuếch đại phi tuyến các đỉnh có độ dốc lớn.
4. **Tích phân cửa sổ trượt (*Moving Window Integration — MWI*):** $m[n] = \frac{1}{L} \sum_{i=0}^{L-1} s[n-i]$ với $L \approx 0,15 \cdot f_s$ ($\sim 150\text{ ms}$), gom các đỉnh Q–R–S thành một xung năng lượng duy nhất.
5. **Ngưỡng thích nghi hai mức & Thời gian trơ sinh lý:** cập nhật động đỉnh tín hiệu ($SPKI$) và đỉnh nhiễu ($NPKI$) theo $TH_{I1} = NPKI + 0,25(SPKI - NPKI)$, kết hợp thời gian trơ $\ge 200\text{ ms}$ và tìm ngược (*Search-back*) khi khoảng trống vượt $1,66 \cdot \overline{RR}$.

Từ chuỗi khoảng $RR_i$, các chỉ số biến thiên nhịp tim (HRV) gồm:
- $\text{CV}_{RR} = \sigma_{RR} / \overline{RR}$ và $\text{SDNN} = \sigma_{RR} \times 1000\text{ (ms)}$
- $\text{RMSSD} = \sqrt{\frac{1}{M-2} \sum (RR_{i+1} - RR_i)^2} \times 1000\text{ (ms)}$
- $\text{pNN50}$: tỷ lệ phần trăm các cặp nhịp liên tiếp chênh lệch quá $50\text{ ms}$.

### 1.5. Cơ sở phân biệt 5 nhóm nhịp và bệnh lý tim mạch

| Nhóm bệnh lý (Nhãn) | Tần số tim (BPM) | Tính quy luật khoảng $RR$ & HRV | Hình thái phức bộ QRS & Sóng P | Đặc trưng miền tần số (FFT) |
| :--- | :---: | :--- | :--- | :--- |
| **1. Nhịp xoang bình thường (`NSR`)** | $60 \div 100$ | Đều đặn ($\text{CV}_{RR} < 8\%$, RMSSD thấp) | QRS hẹp ($< 120\text{ ms}$), đồng dạng cao; sóng P ổn định trước mỗi QRS | Đỉnh tần số nhịp cơ bản $1,0 \div 1,67\text{ Hz}$ và năng lượng QRS tập trung $8 \div 18\text{ Hz}$ |
| **2a. Nhịp chậm (`BRADY`)** | $< 60$ | Đều nhưng khoảng $RR$ kéo dài ($> 1,0\text{ s}$) | QRS hẹp bình thường, hình thái đồng nhất | Tần số lặp nhịp dịch xuống $< 1,0\text{ Hz}$ |
| **2b. Nhịp nhanh (`TACHY`)** | $> 100$ | Đều nhưng khoảng $RR$ rút ngắn ($< 0,6\text{ s}$) | QRS hẹp bình thường | Tần số lặp nhịp dịch lên $> 1,67\text{ Hz}$ |
| **3. Ngoại tâm thu thất (`PVC`)** | Bình thường / thay đổi | Có nhịp **đến sớm** ($RR_{\text{trước}} < 0,82\,\widetilde{RR}$) kèm **khoảng nghỉ bù dài** phía sau | **QRS giãn rộng ($> 120\text{ ms}$ hoặc $> 1,35\times$ nhịp nền)**, biên độ lớn, hình dạng dị biệt ($r_{QRS} < 0,75$), mất sóng P trước nhịp sớm | Năng lượng của nhịp PVC dịch chuyển về dải tần thấp hơn ($5 \div 10\text{ Hz}$) do xung QRS rộng |
| **4. Rung nhĩ (`AFIB`)** | Thường nhanh / thay đổi | **Loạn nhịp hoàn toàn** ($\text{CV}_{RR} > 16\%$, $\text{RMSSD} > 85\text{ ms}$, $\text{pNN50} > 50\%$) | QRS vẫn **hẹp** nhưng **mất sóng P** ($r_P < 0,60$), đường nền thay bằng sóng rung $f$ lăn tăn | Xuất hiện năng lượng sóng rung nhĩ $f$ ở dải **$4 \div 10\text{ Hz}$**, không còn vạch phổ nhịp đơn lẻ sắc nét |
| **5. Ngoại tâm thu nhĩ (`PAC`)** | Bình thường | Có nhịp **đến sớm** ($RR_{\text{trước}} < 0,82\,\widetilde{RR}$), nghỉ bù không hoàn toàn | **QRS vẫn hẹp và giống nhịp nền** (điểm then chốt phân biệt PAC với PVC!), sóng P đến sớm/dị dạng | Phổ QRS hầu như không đổi so với nhịp xoang |

---

## PHẦN 2: PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

### 2.1. Kiến trúc tổng thể: PC GUI kết hợp STM32F411RE Hardware-in-the-Loop (HIL)
Hệ thống gồm hai nhánh xử lý song song giao tiếp qua **USART2 (ST-LINK Virtual COM Port, 115200 bps)**:
- **Nhánh PC (Python / SciPy, `float64`):** nạp file bất kỳ (`.csv`, `.mat`, `.txt`), thực hiện lọc không lệch pha `sosfiltfilt`, phát hiện đỉnh R, phân tích phổ FFT, kiểm định chất lượng tín hiệu (`NOISY`) và phân loại 5 nhóm bệnh lý hiển thị trên giao diện `CustomTkinter + Matplotlib`.
- **Nhánh nhúng NUCLEO-F411RE (C / ARM CMSIS-DSP, `float32`, 84 MHz):** nhận luồng mẫu ECG thô từng khung 512 mẫu (`ECG2`), thực thi lọc Biquad nhân quả `arm_biquad_cascade_df1_f32` và phát hiện đỉnh R theo luồng mẫu (`ecg_detect.c`), đo chính xác số chu kỳ CPU bằng `DWT->CYCCNT` và gửi kết quả (`RES2`) về PC để đối chiếu sai số RMSE và tỷ lệ khớp đỉnh R.

### 2.2. Thiết kế chuỗi lọc khử nhiễu 3 tầng
1. **High-pass Butterworth bậc 2 ($0,5\text{ Hz}$, 1 tầng Biquad):** khử DC và trôi đường nền (trên PC có đệm phản xạ $3\text{ s}$ hai đầu chống gợn biên).
2. **Low-pass Butterworth bậc 4 ($40\text{ Hz}$, 2 tầng Biquad):** khử nhiễu cơ EMG cao tần.
3. **IIR Notch bậc 2 ($50\text{ Hz}$, $Q = 30$, 1 tầng Biquad):** cắt nhiễu điện lưới xoay chiều.
Hệ số cho STM32 được tự động sinh sang định dạng CMSIS $\{b_0, b_1, b_2, -a_1, -a_2\}$ trong `stm32_firmware/ecg_coeffs.h`.

### 2.3. Thiết kế bộ phát hiện đỉnh R bền vững và cây phân loại bệnh lý
- **Cải tiến Pan–Tompkins:** khởi tạo ngưỡng bằng phân vị 75 trong 2 giây đầu, chặn trần cập nhật $\min(\text{val}, 3,0 \cdot SPKI)$ để không bị mù bởi xung nhiễu lớn, hỗ trợ `Search-back` ở $1,66 \cdot \overline{RR}$ với nửa ngưỡng, tinh chỉnh cực trị trong cửa sổ $\pm 75\text{ ms}$ và loại bỏ gai nhiễu $> 3,5\times$ trung vị biên độ đỉnh.
- **Kiểm định chất lượng & Cây phân loại:** từ chối bản ghi nhiễu nếu tương quan chéo trung vị giữa các nhịp $< 0,90$ (`NOISY`); xét ưu tiên `AFIB kèm PVC` $\rightarrow$ `PVC` (dựa trên QRS giãn rộng hoặc tương quan QRS $< 0,75$ ở nhịp đến sớm) $\rightarrow$ `AFIB` ($\text{CV}_{RR} > 16\%$, $\text{RMSSD} > 85\text{ ms}$, $\text{pNN50} > 50\%$ và mất sóng P với $r_P < 0,60$) $\rightarrow$ `PAC` (nhịp đến sớm nhưng QRS hẹp) $\rightarrow$ `BRADY` ($< 60$ BPM) / `TACHY` ($> 100$ BPM) $\rightarrow$ `NSR`.

---

## PHẦN 3: CÁCH THỰC HÀNH VÀ TRIỂN KHAI

1. **Cấu hình STM32CubeIDE cho NUCLEO-F411RE (`stm32_cubeide/ecg_hil_f401re`):**
   - Clock `HSI 16 MHz` qua PLL (`PLLM=16, PLLN=336, PLLP=/4`) đạt `HCLK = 84 MHz`.
   - Bật FPU phần cứng `FPv4-SP-D16` (`-mfloat-abi=hard`), cấu hình `USART2` (`PA2/PA3`, `115200 8N1`), `PA5` (`LED LD2`) nháy theo mỗi khung xử lý và bộ đếm chu kỳ `DWT->CYCCNT`.
2. **Kiểm tra phần cứng và kiểm thử tự động:**
   - Biên dịch và nạp firmware xuống board, chạy `python scripts/test_stm32.py COM9` xác nhận phản hồi đủ `76/76 byte` (`RES2`).
   - Chạy `python tests/test_all.py` đạt `5/5 PASS` (nhãn bệnh lý mẫu, chống gai nhiễu, chống `NaN`, chặn nhiễu trắng `NOISY`, khớp mô phỏng STM32 100%).
3. **Vận hành ứng dụng GUI:**
   - Chạy `python run_app.py`, chọn file `.csv` / `.mat` bất kỳ, chọn cổng `COM9` và bấm **Chạy & So sánh với STM32**, sau đó xuất biểu đồ `300 DPI` vào thư mục `results/`.

---

## PHẦN 4: THỬ NGHIỆM VÀ KẾT QUẢ

### 4.1. Độ chính xác phát hiện đỉnh R trên MIT-BIH và Noise Stress Test
- Trên **6 bản ghi lâm sàng MIT-BIH** (`mit_100_N`, `mit_106_V`, `mit_119_V`, `mit_202_AFIB`, `mit_209_A`, `mit_210_AFIB` — tổng 280 nhịp): đạt **$TP = 277, FP = 1, FN = 3$**, tương ứng **$\text{Se} = 98,93\%$, $\text{PPV} = 99,64\%$, $\text{F1} = 99,28\%$** (5/6 bản ghi đạt tuyệt đối 100%).
- Trên **MIT-BIH Noise Stress Test**: đạt **$\text{F1} = 100,00\%$** ở `118e24` ($\text{SNR} = 24\text{ dB}$), **$\text{F1} = 95,78\%$** ở `118e12` ($\text{SNR} = 12\text{ dB}$) và giảm xuống $64,37\%$ ở `118e00` ($\text{SNR} = 0\text{ dB}$) khi nhiễu điện cực phủ kín dải tần QRS.

### 4.2. Kết quả phân loại bệnh lý và kiểm định độc lập
- Nhận diện chính xác **6/6** bản ghi đại diện (`NSR`, `BRADY`, `TACHY`, `PVC`, `AFIB`, `PAC` — hình minh họa `results/so_sanh_6_dang_benh_ly_ecg.png`).
- Trên **tập kiểm định độc lập 21 đoạn bản ghi MIT-BIH chưa từng xem** (`results/danh_gia_chua_xem.csv`): khớp **15/21 đoạn ($71,4\%$)**; các ca lệch chủ yếu rơi vào nhịp nhanh nhĩ liên tục (gán `TACHY`) hoặc nhiễu chuyển động cục bộ trên chuyển đạo đơn.

### 4.3. Kết quả chạy HIL thực tế trên NUCLEO-F411RE (`COM9`) và đối chiếu với PC

| File dữ liệu | Số mẫu (Thời lượng) | Nhãn PC | Thời gian STM32 (ms) | Tỷ lệ khớp đỉnh R (%) | Sai số lọc RMSE |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `01_normal_NSR.csv` | 4.320 (12 s) | `NSR` | **214,44** | **100,0%** | 0,06622 |
| `04_pvc_ventricular.csv` | 4.320 (12 s) | `PVC` | **211,62** | **92,9%** | 0,09453 |
| `mit_100_N.csv` | 10.800 (30 s) | `NSR` | **534,47** | **100,0%** | 0,04633 |
| `mit_106_V.csv` | 10.800 (30 s) | `PVC` | **495,97** | **100,0%** | 0,16747 |
| `mit_202_AFIB.csv` | 10.800 (30 s) | `AFIB` | **494,92** | **100,0%** | 0,08677 |
| `mit_209_A.csv` | 10.800 (30 s) | `TACHY` | **526,32** | **100,0%** | 0,05043 |

*(Hình chụp đối chiếu thực tế lưu tại `results/stm32_vs_pc_mit202_afib.jpg`)*

- **Tốc độ thời gian thực:** xử lý 30 giây ECG ($10.800$ mẫu) chỉ mất $\sim 510\text{ ms}$ ($\sim 47\text{ }\mu\text{s/mẫu}$ so với chu kỳ lấy mẫu $2.778\text{ }\mu\text{s}$), **nhanh gấp $\sim 59$ lần thời gian thực** ($\sim 1,7\%$ tải CPU).
- **Giải thích sai khác dạng sóng PC vs. STM32:** PC dùng lọc hai chiều `sosfiltfilt` không lệch pha (chỉ chạy offline), còn STM32 dùng lọc Biquad nhân quả một chiều thời gian thực nên có độ trễ nhóm nhỏ và hiện tượng võng âm nhẹ (*undershoot*) ngay sau sườn dốc đứng của phức bộ QRS. Do độ trễ tác động như nhau lên mọi đỉnh R nên vị trí đỉnh R và khoảng $RR$ vẫn trùng khớp **100%** trên cả 4 bản ghi MIT-BIH.

---

## PHẦN 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

1. **Kết luận:** Hệ thống đã giải quyết trọn vẹn bài toán khử nhiễu ECG, phát hiện đỉnh R ($\text{F1} = 99,28\%$ trên MIT-BIH), phân loại 5 nhóm bệnh lý trên giao diện GUI thân thiện và chứng minh khả năng thực thi thời gian thực tốc độ cao trên phần cứng nhúng `STM32F411RE` thông qua mô hình HIL.
2. **Hạn chế:** Phân loại dựa trên luật đặc trưng của 1 chuyển đạo nên còn hạn chế ở các ca nhịp nhanh trên thất liên tục hoặc cần đo chính xác độ chênh đoạn ST.
3. **Hướng phát triển:** Kết nối thêm module cảm biến `AD8232` qua `ADC1 + TIM2` ($360\text{ Hz}$) để thu nhận trực tiếp từ cơ thể người và tích hợp mô hình học máy nhẹ (`1D-CNN` lượng tử hóa `int8` qua `X-CUBE-AI`) ngay trên vi điều khiển.
