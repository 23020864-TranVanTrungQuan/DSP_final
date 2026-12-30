"""
Generate all 17 high-resolution (300 DPI) DSP figures and build the complete,
academically polished Final Report Word document (target: 34-38 pages),
preserving the exact UET-VNU cover page, logo, ornamental border, and typography
from scripts/template_uet_cover.docx.
"""

from __future__ import annotations

import csv
import os
import sys

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from PIL import Image as PILImage
from scipy import signal as sp_signal

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_ROOT = os.path.dirname(PROJECT_ROOT)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")
TEMPLATE_DOCX = os.path.join(PROJECT_ROOT, "scripts", "template_user_cover.docx")
USER_SHOTS_DIR = os.path.join(RESULTS_DIR, "user_screenshots")

sys.path.insert(0, PROJECT_ROOT)
from app.data_loader import load_ecg_file
from app.dsp_pipeline import (
    FilterConfig,
    beat_features,
    beat_similarity,
    compute_fft_spectrum,
    denoise_ecg,
    run_full_analysis,
)
from scripts.docx_math_helpers import (
    add_eq_bilinear,
    add_eq_biquad_diff,
    add_eq_biquad_tf,
    add_eq_df2t,
    add_eq_fft_hanning,
    add_eq_hrv,
    add_eq_metrics_aami,
    add_eq_noise_model,
    add_eq_notch,
    add_eq_pan_tompkins_threshold,
    add_eq_pearson_sqi,
    add_eq_rr_bpm,
    append_rich_math_text,
)
from scripts.generate_extra_figures import generate_all_extra_figures

OUT_DOCX_PROJECT = os.path.join(
    PROJECT_ROOT, "BaoCao_CuoiKi_DSP_ECG_STM32_TranVanTrungQuan_23020864.docx"
)
OUT_DOCX_ROOT = os.path.join(
    WORKSPACE_ROOT, "BaoCao_CuoiKi_DSP_ECG_STM32_HoanChinh.docx"
)

# Academic monochrome palette matching user's formatted report style
C_NAVY = RGBColor(0x00, 0x00, 0x00)
C_BLUE = RGBColor(0x00, 0x00, 0x00)
C_DARK = RGBColor(0x11, 0x11, 0x11)
C_MUTED = RGBColor(0x33, 0x33, 0x33)


# ==============================================================================
# 1. CORE TECHNICAL FIGURES (REUSED & POLISHED)
# ==============================================================================
def generate_block_diagram(out_path: str) -> None:
    fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=300)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    def draw_box(x, y, w, h, text, fc="#E8F4FD", ec="#1565C0", fontsize=8.6, bold=False):
        box = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.08,rounding_size=0.12",
            facecolor=fc, edgecolor=ec, linewidth=1.4,
        )
        ax.add_patch(box)
        ax.text(
            x + w / 2, y + h / 2, text,
            ha="center", va="center", fontsize=fontsize,
            fontweight="bold" if bold else "normal", color="#0D253F",
        )

    def arrow(x1, y1, x2, y2, label="", ly_offset=0.14):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", lw=1.35, color="#37474F"),
        )
        if label:
            ax.text(
                (x1 + x2) / 2, (y1 + y2) / 2 + ly_offset, label,
                ha="center", va="center", fontsize=7.5, fontweight="bold", color="#1A237E",
                bbox=dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="#CFD8DC", lw=0.6),
            )

    draw_box(0.15, 1.85, 1.70, 0.95, "Kho dữ liệu ECG\n5 nhóm bệnh MIT-BIH\n+ Data mẫu (.csv/.mat)", fc="#FFF8E1", ec="#F57F17", bold=True)
    draw_box(2.20, 1.85, 1.65, 0.95, "Chuẩn hóa & Nội suy\n(data_loader.py)\nXử lý NaN, Khử DC", fc="#F3E5F5", ec="#6A1B9A")
    draw_box(4.55, 3.15, 2.45, 1.05, "Nhánh 1: PC DSP (float64)\nLọc 2 chiều sosfiltfilt\n(HP 0,5Hz + Notch 50Hz + LP 40Hz)\n+ Pan–Tompkins + Real FFT", fc="#E3F2FD", ec="#1565C0")
    draw_box(7.65, 3.15, 2.65, 1.05, "Trích xuất đặc trưng & Phân loại\nRR, BPM, HRV, QRS width, r_P\nKiểm tra NOISY + Cây 5 bệnh lý\n(NSR, BRADY/TACHY, PVC, AFIB, PAC)", fc="#E3F2FD", ec="#1565C0")
    draw_box(4.55, 0.45, 2.45, 1.10, "Nhánh 2: NUCLEO-F411RE\nCortex-M4F 84 MHz (FPU float32)\nBiquad DF-I nhân quả (C)\n+ Pan–Tompkins luồng mẫu (C)", fc="#E8F5E9", ec="#2E7D32", bold=True)
    draw_box(7.65, 0.45, 2.65, 1.10, "Giao diện GUI & Đối chiếu HIL\nCustomTkinter + Matplotlib\nĐồ thị Thời gian – Phổ FFT\nĐo DWT->CYCCNT (µs), RMSE, Khớp R", fc="#FCE4EC", ec="#AD1457", bold=True)

    arrow(1.85, 2.32, 2.20, 2.32)
    arrow(3.85, 2.55, 4.55, 3.65, "float64", ly_offset=0.22)
    arrow(3.85, 2.05, 4.55, 1.00, "UART2 (ECG2)", ly_offset=-0.24)
    arrow(7.00, 3.67, 7.65, 3.67)
    arrow(8.97, 3.15, 8.97, 1.55, "Chẩn đoán", ly_offset=0.0)
    arrow(7.00, 1.00, 7.65, 1.00, "RES2", ly_offset=0.22)

    fig.tight_layout(pad=0.2)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_filter_response_plot(out_path: str) -> None:
    fs = 360.0
    nyq = 0.5 * fs
    sos_hp = sp_signal.butter(2, 0.5 / nyq, btype="highpass", output="sos")
    sos_lp = sp_signal.butter(4, 40.0 / nyq, btype="lowpass", output="sos")
    b_n, a_n = sp_signal.iirnotch(50.0, 30.0, fs=fs)
    sos_n = sp_signal.tf2sos(b_n, a_n)
    sos_all = np.vstack([sos_hp, sos_lp, sos_n])

    w, h_hp = sp_signal.sosfreqz(sos_hp, worN=4096, fs=fs)
    _, h_lp = sp_signal.sosfreqz(sos_lp, worN=4096, fs=fs)
    _, h_n = sp_signal.sosfreqz(sos_n, worN=4096, fs=fs)
    _, h_all = sp_signal.sosfreqz(sos_all, worN=4096, fs=fs)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=300)
    ax1.plot(w, 20 * np.log10(np.abs(h_lp) + 1e-9), "--", lw=1.1, color="#FB8C00", label="Low-pass bậc 4 (40 Hz)")
    ax1.plot(w, 20 * np.log10(np.abs(h_n) + 1e-9), ":", lw=1.2, color="#E53935", label="Notch IIR (50 Hz, Q=30)")
    ax1.plot(w, 20 * np.log10(np.abs(h_all) + 1e-9), "-", lw=1.7, color="#1565C0", label="Tổng hợp 3 tầng lọc")
    ax1.axhline(-3, color="gray", ls="--", lw=0.8, alpha=0.7)
    ax1.set_xlim(0, 90)
    ax1.set_ylim(-55, 5)
    ax1.set_title("Đáp ứng biên độ chuỗi lọc (0 – 90 Hz)", fontsize=9.5, fontweight="bold")
    ax1.set_xlabel("Tần số (Hz)", fontsize=8.5)
    ax1.set_ylabel("Biên độ |H(f)| (dB)", fontsize=8.5)
    ax1.grid(True, ls=":", alpha=0.6)
    ax1.legend(loc="lower left", fontsize=7.8)

    mask = w <= 3.0
    ax2.plot(w[mask], 20 * np.log10(np.abs(h_hp[mask]) + 1e-9), "-", lw=1.7, color="#2E7D32", label="High-pass bậc 2 (fc = 0,5 Hz)")
    ax2.axhline(-3, color="gray", ls="--", lw=0.8, label="Ngưỡng -3 dB (0,5 Hz)")
    ax2.axvspan(0, 0.4, color="#FFCDD2", alpha=0.35, label="Vùng trôi đường nền hô hấp")
    ax2.set_xlim(0, 3.0)
    ax2.set_ylim(-35, 3)
    ax2.set_title("Phóng đại vùng tần số thấp (Khử Baseline < 0,5 Hz)", fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("Tần số (Hz)", fontsize=8.5)
    ax2.set_ylabel("Biên độ |H(f)| (dB)", fontsize=8.5)
    ax2.grid(True, ls=":", alpha=0.6)
    ax2.legend(loc="lower right", fontsize=7.8)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_denoising_demo_plot(out_path: str) -> None:
    sample_file = os.path.join(DATA_DIR, "00_data_mau", "01_normal_NSR.csv")
    d = load_ecg_file(sample_file)
    filt = denoise_ecg(d.signal, d.fs, FilterConfig(), zero_phase=True)
    freqs, mag_raw = compute_fft_spectrum(d.signal, d.fs)
    _, mag_filt = compute_fft_spectrum(filt, d.fs)

    t = np.arange(len(d.signal)) / d.fs
    m_t = t <= 6.0
    m_f = freqs <= 65.0

    fig, axes = plt.subplots(2, 2, figsize=(10.8, 5.1), dpi=300)
    axes[0, 0].plot(t[m_t], d.signal[m_t] - np.mean(d.signal), color="#78909C", lw=0.9)
    axes[0, 0].set_title("(a) Tín hiệu ECG trước lọc (Trôi nền 0,25Hz + Lưới 50Hz + EMG)", fontsize=8.8, fontweight="bold")
    axes[0, 0].set_xlabel("Thời gian (s)", fontsize=8)
    axes[0, 0].set_ylabel("Biên độ (mV)", fontsize=8)
    axes[0, 0].grid(True, ls=":", alpha=0.6)

    axes[0, 1].plot(t[m_t], filt[m_t], color="#1565C0", lw=1.2)
    axes[0, 1].set_title("(b) Tín hiệu ECG sau chuỗi lọc 3 tầng (Đường nền phẳng, rõ P–QRS–T)", fontsize=8.8, fontweight="bold")
    axes[0, 1].set_xlabel("Thời gian (s)", fontsize=8)
    axes[0, 1].set_ylabel("Biên độ (mV)", fontsize=8)
    axes[0, 1].grid(True, ls=":", alpha=0.6)

    axes[1, 0].plot(freqs[m_f], mag_raw[m_f], color="#C62828", lw=1.0)
    axes[1, 0].annotate("Trôi nền\n0,25 Hz", xy=(0.3, mag_raw[m_f].max() * 0.85), xytext=(6, mag_raw[m_f].max() * 0.78),
                        arrowprops=dict(arrowstyle="->", color="#C62828"), fontsize=7.8, fontweight="bold")
    axes[1, 0].annotate("Nhiễu lưới\n50 Hz", xy=(50.0, np.max(mag_raw[(freqs > 48) & (freqs < 52)])),
                        xytext=(36, mag_raw[m_f].max() * 0.62),
                        arrowprops=dict(arrowstyle="->", color="#C62828"), fontsize=7.8, fontweight="bold")
    axes[1, 0].set_title("(c) Phổ biên độ FFT trước lọc (Xuất hiện vạch nhiễu lớn)", fontsize=8.8, fontweight="bold")
    axes[1, 0].set_xlabel("Tần số (Hz)", fontsize=8)
    axes[1, 0].set_ylabel("Biên độ phổ", fontsize=8)
    axes[1, 0].grid(True, ls=":", alpha=0.6)

    axes[1, 1].plot(freqs[m_f], mag_filt[m_f], color="#2E7D32", lw=1.1)
    axes[1, 1].axvline(50.0, color="gray", ls="--", lw=0.8, label="50 Hz đã bị triệt tiêu")
    axes[1, 1].set_title("(d) Phổ biên độ FFT sau lọc (Giữ trọn năng lượng ECG 0,5–40 Hz)", fontsize=8.8, fontweight="bold")
    axes[1, 1].set_xlabel("Tần số (Hz)", fontsize=8)
    axes[1, 1].set_ylabel("Biên độ phổ", fontsize=8)
    axes[1, 1].legend(loc="upper right", fontsize=7.8)
    axes[1, 1].grid(True, ls=":", alpha=0.6)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_pan_tompkins_steps_plot(out_path: str) -> None:
    pvc_file = os.path.join(DATA_DIR, "03_ngoai_tam_thu_that_PVC", "mit_106_PVC.csv")
    d = load_ecg_file(pvc_file)
    res = run_full_analysis(d.signal, d.fs)
    y = res.filtered_signal
    fs = d.fs

    sos_bp = sp_signal.butter(2, [5.0 / (0.5 * fs), 15.0 / (0.5 * fs)], btype="bandpass", output="sos")
    bp = sp_signal.sosfiltfilt(sos_bp, y)
    diff_sig = np.gradient(bp)
    sq_sig = diff_sig ** 2
    win_len = int(round(0.150 * fs))
    mwi = np.convolve(sq_sig, np.ones(win_len) / win_len, mode="same")

    t = np.arange(len(y)) / fs
    mask = t <= 6.5
    pks = res.r_peaks[t[res.r_peaks] <= 6.5]

    fig, axes = plt.subplots(5, 1, figsize=(10.5, 6.8), sharex=True, dpi=300)
    axes[0].plot(t[mask], y[mask], color="#1565C0", lw=1.1)
    axes[0].scatter(t[pks], y[pks], color="#D32F2F", s=24, zorder=5, label="Đỉnh R định vị cuối cùng")
    axes[0].set_title("Bước 0: Tín hiệu ECG sau lọc 3 tầng (mit_106_PVC.csv — gồm nhịp thường và nhịp PVC giãn rộng)", fontsize=8.8, fontweight="bold")
    axes[0].legend(loc="upper right", fontsize=7.8)

    axes[1].plot(t[mask], bp[mask], color="#00838F", lw=1.0)
    axes[1].set_title("Bước 1: Sau bộ lọc thông dải QRS (5 – 15 Hz) — Triệt tiêu sóng P, sóng T chậm", fontsize=8.8, fontweight="bold")

    axes[2].plot(t[mask], diff_sig[mask], color="#6A1B9A", lw=1.0)
    axes[2].set_title("Bước 2: Sau phép lấy đạo hàm d[n] — Làm nổi bật các sườn dốc đứng của phức bộ QRS", fontsize=8.8, fontweight="bold")

    axes[3].plot(t[mask], sq_sig[mask], color="#EF6C00", lw=1.0)
    axes[3].set_title("Bước 3: Sau phép bình phương s[n] = d²[n] — Khuếch đại phi tuyến đỉnh năng lượng QRS", fontsize=8.8, fontweight="bold")

    th_approx = np.percentile(mwi[mask], 40) + 0.25 * (np.median(mwi[pks]) - np.percentile(mwi[mask], 40))
    axes[4].plot(t[mask], mwi[mask], color="#2E7D32", lw=1.2, label="Tích phân cửa sổ trượt MWI (150 ms)")
    axes[4].axhline(th_approx, color="#C62828", ls="--", lw=1.0, label="Mức ngưỡng thích nghi TH_I1")
    axes[4].set_title("Bước 4 & 5: Tích phân cửa sổ trượt MWI (L = 54 mẫu = 150 ms) và so sánh ngưỡng thích nghi", fontsize=8.8, fontweight="bold")
    axes[4].set_xlabel("Thời gian (s)", fontsize=8.5)
    axes[4].legend(loc="upper right", fontsize=7.8)

    for ax in axes:
        ax.grid(True, ls=":", alpha=0.6)
        ax.tick_params(labelsize=7.8)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_decision_tree_plot(out_path: str) -> None:
    fig, ax = plt.subplots(figsize=(10.2, 4.7), dpi=300)
    ax.set_xlim(0, 10.2)
    ax.set_ylim(0, 4.7)
    ax.axis("off")

    def node(x, y, w, h, txt, fc="#E3F2FD", ec="#1565C0", bold=False, fs=7.9):
        b = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.1", facecolor=fc, edgecolor=ec, lw=1.2)
        ax.add_patch(b)
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal")

    def arr(x1, y1, x2, y2, lbl=""):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#455A64"))
        if lbl:
            ax.text((x1 + x2) / 2 + 0.06, (y1 + y2) / 2, lbl, fontsize=7.4, color="#37474F", fontweight="bold")

    node(0.3, 3.8, 2.7, 0.68, "1. Kiểm tra chất lượng (SQI)\nTương quan nhịp ≥ 0,90 & ≥ 3 đỉnh R?", fc="#FFF8E1", ec="#F57F17", bold=True)
    node(0.3, 2.75, 2.7, 0.72, "2. Có 2–10% nhịp PVC rộng &\nRR còn lại vẫn loạn + mất sóng P?", fc="#E3F2FD", ec="#1565C0")
    node(0.3, 1.70, 2.7, 0.72, "3. Có nhịp đến sớm kèm QRS rộng\n(>1,35× nền) hoặc r_QRS < 0,75?", fc="#E3F2FD", ec="#1565C0")
    node(0.3, 0.65, 2.7, 0.72, "4. CV_RR > 16%, RMSSD > 85 ms,\npNN50 > 50% & Mất sóng P (r_P<0,6)?", fc="#E3F2FD", ec="#1565C0")

    node(3.8, 3.8, 2.5, 0.68, "NOISY / UNKNOWN\nTừ chối chẩn đoán", fc="#ECEFF1", ec="#607D8B", bold=True)
    node(3.8, 2.75, 2.5, 0.72, "AFIB + PVC\nRung nhĩ kèm ngoại tâm thu thất", fc="#FFEBEE", ec="#C62828", bold=True)
    node(3.8, 1.70, 2.5, 0.72, "PVC\nNgoại tâm thu thất", fc="#FFF3E0", ec="#EF6C00", bold=True)
    node(3.8, 0.65, 2.5, 0.72, "AFIB\nRung nhĩ loạn nhịp hoàn toàn", fc="#FFEBEE", ec="#C62828", bold=True)

    node(6.9, 2.75, 2.95, 0.72, "5. Có nhịp đến sớm (<0,82 RR)\nnhưng QRS hẹp & CV_RR > 8%?", fc="#E3F2FD", ec="#1565C0")
    node(6.9, 3.8, 2.95, 0.68, "PAC — Ngoại tâm thu nhĩ", fc="#FFF3E0", ec="#EF6C00", bold=True)
    node(6.9, 1.70, 2.95, 0.72, "6. Xét tần số nhịp tim BPM\n(< 60 | 60..100 | > 100 BPM)", fc="#E3F2FD", ec="#1565C0")
    node(6.9, 0.45, 2.95, 0.92, "BRADY (< 60 BPM)\nNSR (60–100 BPM, Bình thường)\nTACHY (> 100 BPM)", fc="#E8F5E9", ec="#2E7D32", bold=True)

    arr(3.0, 4.14, 3.8, 4.14, "Không")
    arr(1.65, 3.8, 1.65, 3.47, "Đạt")
    arr(3.0, 3.11, 3.8, 3.11, "Có")
    arr(1.65, 2.75, 1.65, 2.42, "Không")
    arr(3.0, 2.06, 3.8, 2.06, "Có")
    arr(1.65, 1.70, 1.65, 1.37, "Không")
    arr(3.0, 1.01, 3.8, 1.01, "Có")
    ax.plot([1.65, 1.65, 6.6, 6.6, 6.9], [0.65, 0.25, 0.25, 3.11, 3.11], color="#455A64", lw=1.1)
    ax.annotate("", xy=(6.9, 3.11), xytext=(6.75, 3.11), arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#455A64"))
    ax.text(4.0, 0.30, "Không", fontsize=7.4, color="#37474F", fontweight="bold")
    arr(8.37, 3.47, 8.37, 3.80, "Có")
    arr(8.37, 2.75, 8.37, 2.42, "Không")
    arr(8.37, 1.70, 8.37, 1.37, "")

    fig.tight_layout(pad=0.2)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_rr_tachogram_comparison(out_path: str) -> None:
    specs = [
        ("01_nhip_binh_thuong_NSR/mit_100_NSR.csv", "1. NSR (mit_100) — RR phẳng, ổn định ~0,73 s", "#2E7D32"),
        ("02_nhip_cham_nhanh_BRADY_TACHY/mit_117_BRADY.csv", "2a. BRADY (mit_117) — RR kéo dài ~1,20 s (<60 BPM)", "#0277BD"),
        ("02_nhip_cham_nhanh_BRADY_TACHY/mit_213_TACHY.csv", "2b. TACHY (mit_213) — RR rút ngắn ~0,54 s (>100 BPM)", "#00838F"),
        ("03_ngoai_tam_thu_that_PVC/mit_119_PVC.csv", "3. PVC (mit_119) — Răng cưa: Nhịp đến sớm + Nghỉ bù dài", "#EF6C00"),
        ("04_rung_nhi_AFIB/mit_202_AFIB.csv", "4. AFIB (mit_202) — RR dao động hỗn loạn hoàn toàn", "#C62828"),
        ("05_ngoai_tam_thu_nhi_PAC/mit_222_PAC.csv", "5. PAC (mit_222) — Nhịp nhĩ đến sớm sụt RR cục bộ", "#6A1B9A"),
    ]
    fig, axes = plt.subplots(3, 2, figsize=(10.8, 6.2), dpi=300)
    for ax, (rel, title, col) in zip(axes.ravel(), specs):
        d = load_ecg_file(os.path.join(DATA_DIR, rel))
        res = run_full_analysis(d.signal, d.fs)
        idx = np.arange(1, len(res.rr_intervals_s) + 1)
        ax.plot(idx, res.rr_intervals_s, "-o", color=col, lw=1.2, markersize=3.5)
        ax.axhline(np.median(res.rr_intervals_s), color="gray", ls="--", lw=0.8, alpha=0.7)
        ax.set_ylim(0.25, 1.55)
        ax.set_title(title, fontsize=8.5, fontweight="bold")
        ax.set_xlabel("Chỉ số nhịp thứ i", fontsize=7.8)
        ax.set_ylabel("Khoảng RR (s)", fontsize=7.8)
        ax.grid(True, ls=":", alpha=0.6)
        ax.tick_params(labelsize=7.8)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


# ==============================================================================
# 2. WORD DOCUMENT HELPERS (PROPER STYLES, FIXED TABLES, TOC, CALLOUTS)
# ==============================================================================
def set_cell_shading(cell, hex_color: str) -> None:
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def set_cell_margins(cell, top=55, bottom=55, left=80, right=80) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        "</w:tcMar>"
    )
    tcPr.append(tcMar)


def set_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="222222"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="222222"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="444444"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="444444"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def configure_styles(doc) -> None:
    """Configure Heading 1/2/3 and enable automatic field update on open."""
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)

    # Normal text style
    st_n = doc.styles["Normal"]
    st_n.font.name = "Times New Roman"
    st_n.font.size = Pt(12.0)
    st_n.font.color.rgb = C_DARK

    # Compact TOC 1 / TOC 2 styles so full Table of Contents fits cleanly on 1 page
    for toc_name, sz_pt, sp_after, is_bold in [("TOC 1", 9.6, 0.3, True), ("TOC 2", 9.2, 0.2, False)]:
        if toc_name in doc.styles:
            ts = doc.styles[toc_name]
        else:
            from docx.enum.style import WD_STYLE_TYPE
            ts = doc.styles.add_style(toc_name, WD_STYLE_TYPE.PARAGRAPH)
        ts.font.name = "Times New Roman"
        ts.font.size = Pt(sz_pt)
        ts.font.bold = is_bold
        ts.paragraph_format.space_before = Pt(0)
        ts.paragraph_format.space_after = Pt(sp_after)
        ts.paragraph_format.line_spacing = 1.00

    # Heading 1 (PHẦN / MỞ ĐẦU / PHỤ LỤC / TÀI LIỆU THAM KHẢO)
    h1 = doc.styles["Heading 1"]
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(16.0)
    h1.font.bold = True
    h1.font.color.rgb = C_NAVY
    h1.paragraph_format.keep_with_next = True

    # Heading 2 (1.1, 1.2, ...)
    h2 = doc.styles["Heading 2"]
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(14.0)
    h2.font.bold = True
    h2.font.italic = False
    h2.font.color.rgb = C_BLUE
    h2.paragraph_format.keep_with_next = True

    # Heading 3 (a), b), 1), 2)...)
    h3 = doc.styles["Heading 3"]
    h3.font.name = "Times New Roman"
    h3.font.size = Pt(12.0)
    h3.font.bold = True
    h3.font.italic = True
    h3.font.color.rgb = C_DARK
    h3.paragraph_format.keep_with_next = True


def add_page_break(doc) -> None:
    doc.add_page_break()


def add_heading_1(doc, text: str, page_break_before: bool = False):
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2 if page_break_before else 7)
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.keep_with_next = True
    if page_break_before:
        p.paragraph_format.page_break_before = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(16.0)
    r.bold = True
    r.font.color.rgb = C_NAVY
    # Clean black heading without blue rule (user format)
    return p


def add_heading_2(doc, text: str):
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(14.0)
    r.bold = True
    r.font.color.rgb = C_BLUE
    return p


def add_heading_3(doc, text: str):
    p = doc.add_paragraph(style="Heading 3")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(4.5)
    p.paragraph_format.space_after = Pt(1.8)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12.0)
    r.bold = True
    r.italic = True
    r.font.color.rgb = C_DARK
    return p


def add_body(doc, text: str, bold_prefix: str = "", space_after_pt: float = 2.6):
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(min(space_after_pt, 2.8))
    p.paragraph_format.line_spacing = 1.11
    if bold_prefix:
        append_rich_math_text(p, bold_prefix, font_pt=12.0, base_bold=True)
    append_rich_math_text(p, text, font_pt=12.0)
    return p


def add_bullet(doc, bold_prefix: str, text: str):
    p = doc.add_paragraph(style="List Paragraph")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.28)
    p.paragraph_format.first_line_indent = Inches(-0.15)
    p.paragraph_format.space_after = Pt(1.8)
    p.paragraph_format.line_spacing = 1.09
    r_dash = p.add_run("–  ")
    r_dash.font.color.rgb = C_DARK
    if bold_prefix:
        append_rich_math_text(p, bold_prefix, font_pt=12.0, base_bold=True)
    append_rich_math_text(p, text, font_pt=12.0)
    return p


def add_callout(doc, title: str, body_text: str, bg_hex: str = "EEF5FC", border_hex: str = "1565C0"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl._tbl.tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tbl._tbl.tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{int(6.45 * 1440)}" w:type="dxa"/>'))
    row = tbl.rows[0]
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    cell = row.cells[0]
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(6.45 * 1440)}" w:type="dxa"/>'))
    set_cell_shading(cell, bg_hex)
    set_cell_margins(cell, top=80, bottom=80, left=140, right=120)
    cell._tc.get_or_add_tcPr().append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD8E6"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD8E6"/>'
            f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{border_hex}"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD8E6"/>'
            "</w:tcBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.20
    append_rich_math_text(p, title + " ", font_pt=10.5, base_bold=True)
    append_rich_math_text(p, body_text, font_pt=10.5)
    sp = doc.add_paragraph(style="Normal")
    sp.paragraph_format.space_after = Pt(3)


def add_toc_page(doc) -> None:
    """Insert a native Word Table of Contents field (updated via Word COM)."""
    p_title = doc.add_paragraph(style="Normal")
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(8)
    p_title.paragraph_format.space_after = Pt(10)
    rt = p_title.add_run("MỤC LỤC")
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(15)
    rt.bold = True
    rt.font.color.rgb = C_NAVY
    # Clean black TOC title without blue rule

    p = doc.add_paragraph(style="Normal")
    p.paragraph_format.space_after = Pt(6)
    run_begin = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(fld_begin)

    run_instr = p.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    run_instr._r.append(instr)

    run_sep = p.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(fld_sep)

    run_placeholder = p.add_run("Mục lục sẽ được tự động cập nhật khi mở bằng Microsoft Word...")
    run_placeholder.italic = True
    run_placeholder.font.color.rgb = C_MUTED

    run_end = p.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run_end._r.append(fld_end)


def add_table_styled(
    doc,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_aligns=None,
    col_widths_in: list[float] | None = None,
    font_pt: float = 10.0,
    cell_pad_v: int = 20,
    cell_pad_h: int = 38,
    trailing_space: bool = True,
):
    cap = doc.add_paragraph(style="Normal")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(5)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.keep_with_next = True
    rc = cap.add_run(caption)
    rc.italic = True
    rc.font.size = Pt(10.5)
    rc.font.color.rgb = C_NAVY

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    # Set fixed layout + explicit column widths to prevent ugly word splits
    if col_widths_in and len(col_widths_in) == len(headers):
        total_w = int(round(sum(col_widths_in) * 1440))
        tblPr = tbl._tbl.tblPr
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_w}" w:type="dxa"/>'))
        tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
        tblGrid = tbl._tbl.tblGrid
        if tblGrid is not None:
            for child in list(tblGrid):
                tblGrid.remove(child)
            for w_in in col_widths_in:
                gc = OxmlElement("w:gridCol")
                gc.set(qn("w:w"), str(int(round(w_in * 1440))))
                tblGrid.append(gc)

    # Header row with tblHeader (repeat on page break) and cantSplit
    hdr_row = tbl.rows[0]
    trPr_h = hdr_row._tr.get_or_add_trPr()
    trPr_h.append(OxmlElement("w:tblHeader"))
    trPr_h.append(OxmlElement("w:cantSplit"))

    for j, htxt in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "F2F2F2")
        set_cell_margins(cell, top=max(16, cell_pad_v + 6), bottom=max(16, cell_pad_v + 6), left=cell_pad_h, right=cell_pad_h)
        if col_widths_in:
            cell._tc.get_or_add_tcPr().append(
                parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(round(col_widths_in[j] * 1440))}" w:type="dxa"/>')
            )
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        append_rich_math_text(p, htxt, font_pt=font_pt, base_bold=True)

    # Data rows with cantSplit and subtle zebra striping
    for i, row_data in enumerate(rows):
        row = tbl.rows[i + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        is_summary = row_data[0].startswith(("Tổng", "TONG"))
        bg = "EAEAEA" if is_summary else None
        for j, val in enumerate(row_data):
            cell = row.cells[j]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if bg:
                set_cell_shading(cell, bg)
            set_cell_margins(cell, top=cell_pad_v, bottom=cell_pad_v, left=cell_pad_h, right=cell_pad_h)
            if col_widths_in:
                cell._tc.get_or_add_tcPr().append(
                    parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(round(col_widths_in[j] * 1440))}" w:type="dxa"/>')
                )
            p = cell.paragraphs[0]
            align = col_aligns[j] if (col_aligns and j < len(col_aligns)) else WD_ALIGN_PARAGRAPH.LEFT
            p.alignment = align
            p.paragraph_format.space_before = Pt(1.0)
            p.paragraph_format.space_after = Pt(1.0)
            p.paragraph_format.line_spacing = 1.03
            append_rich_math_text(p, val, font_pt=font_pt, base_bold=is_summary)

    if trailing_space:
        sp = doc.add_paragraph(style="Normal")
        sp.paragraph_format.space_after = Pt(3)
    return tbl


def add_figure(doc, img_path: str, caption: str, width_inches: float = 5.75):
    if not os.path.exists(img_path):
        print(f"WARNING: Missing figure {img_path}")
        return
    width_inches = min(width_inches, 5.75)
    p_img = doc.add_paragraph(style="Normal")
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(1.5)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(img_path, width=Inches(width_inches))

    p_cap = doc.add_paragraph(style="Normal")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(5)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.size = Pt(10.5)
    rc.font.color.rgb = C_MUTED


def add_code_block(doc, title: str, code_text: str, font_pt: float = 7.0):
    if title:
        pt = doc.add_paragraph(style="Normal")
        pt.paragraph_format.space_before = Pt(5)
        pt.paragraph_format.space_after = Pt(2)
        pt.paragraph_format.keep_with_next = True
        rt = pt.add_run(title)
        rt.bold = True
        rt.italic = True
        rt.font.size = Pt(10.0)
        rt.font.color.rgb = C_NAVY

    lines = code_text.replace("\r\n", "\n").strip("\n").split("\n")
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl._tbl.tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tbl._tbl.tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{int(6.48 * 1440)}" w:type="dxa"/>'))
    cell = tbl.rows[0].cells[0]
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(6.48 * 1440)}" w:type="dxa"/>'))
    set_cell_shading(cell, "F7F7F7")
    set_cell_margins(cell, top=24, bottom=24, left=70, right=60)
    cell._tc.get_or_add_tcPr().append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="BBBBBB"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="BBBBBB"/>'
            '<w:left w:val="single" w:sz="12" w:space="0" w:color="444444"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="BBBBBB"/>'
            "</w:tcBorders>"
        )
    )
    for idx, line in enumerate(lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 0.92
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(font_pt)
        r.font.color.rgb = RGBColor(0x11, 0x11, 0x11)


# ==============================================================================
# 3. MAIN REPORT BUILDER (34-38 PAGES)
# ==============================================================================
def build_report() -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    if not os.path.exists(TEMPLATE_DOCX):
        raise FileNotFoundError(f"Không tìm thấy template bìa UET: {TEMPLATE_DOCX}")

    # Generate core + extra 300 DPI figures
    fig1 = os.path.join(RESULTS_DIR, "hinh1_so_do_khoi_he_thong.png")
    fig3 = os.path.join(RESULTS_DIR, "hinh2_dap_ung_tan_so_3_tang_loc.png")
    fig5 = os.path.join(RESULTS_DIR, "hinh3_khu_nhieu_thoi_gian_fft.png")
    fig5_gui = os.path.join(USER_SHOTS_DIR, "01.png")
    fig6 = os.path.join(RESULTS_DIR, "hinh4_pan_tompkins_5_buoc.png")
    fig7 = os.path.join(RESULTS_DIR, "hinh3_cay_quyet_dinh_phan_loai.png")
    fig13 = os.path.join(RESULTS_DIR, "hinh7_tachogram_rr_5_benh_mitbih.png")
    fig_gui_nsr = os.path.join(USER_SHOTS_DIR, "mit_100_NSR.png")
    fig_gui_brady = os.path.join(USER_SHOTS_DIR, "mit_117_BRADY.png")
    fig_gui_tachy = os.path.join(USER_SHOTS_DIR, "mit_213_BRADY.png")  # actual mit_213_TACHY.csv
    fig_gui_pvc = os.path.join(USER_SHOTS_DIR, "mit_106_PVC.png")
    fig_gui_afib = os.path.join(USER_SHOTS_DIR, "mit_221_BRADY.png")   # actual mit_221_AFIB.csv
    fig_gui_pac = os.path.join(USER_SHOTS_DIR, "mit_222_PAC.png")
    fig16 = os.path.join(USER_SHOTS_DIR, "mit_202_AFIB.png")

    fig8_pinout = os.path.join(PROJECT_ROOT, "Cấu hình stm32.png")
    fig9_clock = os.path.join(PROJECT_ROOT, "Cấu hình stm32_cc.png")

    print("Generating core 300 DPI figures...")
    generate_block_diagram(fig1)
    generate_filter_response_plot(fig3)
    generate_denoising_demo_plot(fig5)
    generate_pan_tompkins_steps_plot(fig6)
    generate_decision_tree_plot(fig7)
    generate_rr_tachogram_comparison(fig13)

    print("Generating 8 extra 300 DPI figures...")
    extra = generate_all_extra_figures()
    fig2 = extra["sw_arch"]
    fig4 = extra["pole_zero"]
    fig_pwave = extra["p_wave"]
    fig10 = extra["robust"]
    fig11 = extra["noise_stress"]
    fig14 = extra["feat_fft"]
    fig15 = extra["cm_blind"]
    fig17 = extra["hil_bench"]

    # Load template and preserve exact UET cover page (indices 0..13)
    doc = docx.Document(TEMPLATE_DOCX)
    configure_styles(doc)

    body = doc.element.body
    for child in list(body)[17:]:
        if not child.tag.endswith("sectPr"):
            body.remove(child)

    # ==========================================================================
    # FRONT MATTER: MỤC LỤC, DANH MỤC HÌNH, BẢNG, TỪ VIẾT TẮT
    # ==========================================================================
    add_toc_page(doc)

    add_heading_1(doc, "DANH MỤC HÌNH VẼ", page_break_before=True)
    fig_list = [
        ["Hình 1", "Sơ đồ khối kiến trúc hệ thống xử lý ECG lai PC GUI và STM32F411RE HIL"],
        ["Hình 2", "Sơ đồ kiến trúc mô-đun phần mềm và luồng dữ liệu toàn hệ thống"],
        ["Hình 3", "Đáp ứng biên độ tần số |H(f)| (dB) của chuỗi lọc 3 tầng ở f_s = 360 Hz"],
        ["Hình 4", "Giản đồ Cực–Không (Pole–Zero) mặt phẳng z và độ trễ nhóm τ_g(f) của chuỗi lọc IIR"],
        ["Hình 5", "Hiệu quả khử nhiễu 3 tầng trên miền thời gian và phổ biên độ FFT (01_normal_NSR.csv)"],
        ["Hình 6", "Ảnh chụp GUI chạy thật STM32 COM3 khử nhiễu 3 tầng trên 01_normal_NSR.csv"],
        ["Hình 7", "Năm bước biến đổi trung gian của thuật toán Pan–Tompkins trên mit_106_PVC.csv"],
        ["Hình 8", "Phát hiện sóng P trên nhịp mẫu trung vị: Nhanh xoang vs. SVT vs. AFib"],
        ["Hình 9", "Lưu đồ tầng kiểm định chất lượng SQI và cây quyết định phân loại 5 nhóm bệnh"],
        ["Hình 10", "Cấu hình chân ngoại vi (Pinout) STM32F411RETx LQFP64 trên STM32CubeMX"],
        ["Hình 11", "Cấu hình cây xung nhịp (Clock Configuration) đạt HCLK = 84 MHz trên STM32CubeMX"],
        ["Hình 12", "Minh họa trực quan 3 kịch bản kiểm thử bền vững trong tests/test_all.py"],
        ["Hình 13", "Dạng sóng và hiệu năng phát hiện đỉnh R trên bộ MIT-BIH Noise Stress Test (24/12/0 dB)"],
        ["Hình 14", "Bộ ảnh chụp GUI chạy thật STM32 COM3 cho 5 nhóm bệnh MIT-BIH (Hình 14a–14f)"],
        ["Hình 15", "Đối chiếu đồ thị chuỗi khoảng RR (Tachogram) thực tế giữa 5 nhóm bệnh MIT-BIH"],
        ["Hình 16", "Phân cụm đặc trưng trên 24 bản ghi MIT-BIH, phổ FFT chuẩn hóa và bản ghi A00027.mat"],
        ["Hình 17", "Ma trận nhầm lẫn và độ nhạy theo lớp trên 21 đoạn kiểm định mù chưa từng xem"],
        ["Hình 18", "Ảnh chụp GUI chạy thật STM32 COM3 đối chiếu PC vs. STM32 trên mit_202_AFIB.csv"],
        ["Hình 19", "Biểu đồ hiệu năng thời gian thực, chi phí UART và sai số RMSE trên NUCLEO-F411RE"],
    ]
    add_table_styled(
        doc,
        "Danh mục các hình vẽ kỹ thuật và đồ thị thực nghiệm trong báo cáo",
        ["Ký hiệu", "Tên hình vẽ"],
        fig_list,
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        col_widths_in=[0.85, 5.65],
        font_pt=10.0,
        cell_pad_v=13,
    )

    add_heading_1(doc, "DANH MỤC BẢNG BIỂU")
    tbl_list = [
        ["Bảng 1", "Thông số sinh lý điện học và dải tần số đặc trưng của các thành phần sóng ECG"],
        ["Bảng 2", "Đặc tính phổ và tác hại của các nguồn nhiễu đặc trưng trong xử lý ECG"],
        ["Bảng 3", "Bảng đối chiếu 5 phân nhóm bệnh lý tim mạch trên 4 trục đặc trưng DSP"],
        ["Bảng 4", "Hệ số bộ lọc số Biquad chuẩn hóa ở f_s = 360 Hz lưu trong Flash (ecg_coeffs.h)"],
        ["Bảng 5", "So sánh thiết kế thuật toán Pan–Tompkins giữa nhánh PC (offline) và STM32 (luồng mẫu)"],
        ["Bảng 6", "Tổng hợp các ngưỡng định lượng của tầng SQI và cây quyết định phân loại 5 bệnh"],
        ["Bảng 7", "Đặc tả giao thức khung truyền nhị phân Little-Endian ECG2 / RES2 (USART2 115200 bps)"],
        ["Bảng 8", "Phân bổ bộ nhớ SRAM và cấu hình ngoại vi trên STM32F411RET6 (128 KB SRAM)"],
        ["Bảng 9", "Cấu trúc kho dữ liệu ECG theo 6 thư mục con trong project_cuoi_ki/data/"],
        ["Bảng 10", "Bảng định dạng tệp đầu vào hỗ trợ bởi mô-đun app/data_loader.py"],
        ["Bảng 11", "Kết quả chạy bộ kiểm thử hồi quy tự động tests/test_all.py (8 kịch bản — 8/8 PASS)"],
        ["Bảng 12", "Kết quả phát hiện đỉnh R và phân loại trên 24 bản ghi MIT-BIH và 3 bản ghi Noise Stress"],
        ["Bảng 13", "Kết quả kiểm định mù tại phút 5, 15, 25 trên 7 bệnh nhân MIT-BIH độc lập"],
        ["Bảng 14", "Kết quả thực thi HIL thực tế trên NUCLEO-F411RE (84 MHz, cổng COM9, Debug -O0)"],
    ]
    add_table_styled(
        doc,
        "Danh mục các bảng số liệu và đặc tả kỹ thuật trong báo cáo",
        ["Ký hiệu", "Tên bảng"],
        tbl_list,
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        col_widths_in=[0.85, 5.65],
        font_pt=10.0,
        cell_pad_v=13,
        trailing_space=False,
    )

    add_heading_1(doc, "DANH MỤC TỪ VIẾT TẮT", page_break_before=True)
    abbr_rows = [
        ["AAMI", "Association for the Advancement of Medical Instrumentation — Hiệp hội phát triển thiết bị y tế"],
        ["ADC", "Analog-to-Digital Converter — Bộ chuyển đổi tương tự sang số"],
        ["AFib / AFIB", "Atrial Fibrillation — Rung nhĩ (loạn nhịp hoàn toàn do mất chỉ huy nút xoang)"],
        ["BPM", "Beats Per Minute — Số nhịp tim trong một phút"],
        ["BRADY", "Bradycardia — Nhịp tim chậm (< 60 BPM lúc nghỉ)"],
        ["CMSIS-DSP", "Cortex Microcontroller Software Interface Standard – Digital Signal Processing"],
        ["CV_RR", "Coefficient of Variation of RR — Hệ số biến thiên khoảng cách giữa hai đỉnh R liên tiếp"],
        ["DF-I / DF-II T", "Direct Form I / Transposed Direct Form II — Cấu trúc thực thi bộ lọc IIR Biquad"],
        ["DSP", "Digital Signal Processing — Xử lý tín hiệu số"],
        ["DWT->CYCCNT", "Data Watchpoint and Trace Cycle Counter — Thanh ghi đếm chu kỳ xung nhịp lõi ARM Cortex-M"],
        ["ECG", "Electrocardiogram — Điện tâm đồ"],
        ["EMG", "Electromyogram — Tín hiệu điện cơ (nguồn nhiễu cao tần trên ECG)"],
        ["F1-score", "Điểm điều hòa kết hợp giữa Độ nhạy (Sensitivity) và Độ chính xác dương (PPV)"],
        ["FFT / rFFT", "Fast Fourier Transform / Real FFT — Biến đổi Fourier nhanh (cho tín hiệu thực)"],
        ["FN / FP / TP", "False Negative (bỏ sót) / False Positive (báo nhầm) / True Positive (bắt đúng)"],
        ["FPU", "Floating-Point Unit — Khối xử lý dấu phẩy động phần cứng (FPv4-SP-D16 trên Cortex-M4F)"],
        ["GUI", "Graphical User Interface — Giao diện đồ họa người dùng"],
        ["HIL", "Hardware-in-the-Loop — Kiến trúc kiểm thử có phần cứng trong vòng lặp"],
        ["HP / LP", "High-Pass / Low-Pass — Bộ lọc thông cao / Bộ lọc thông thấp"],
        ["HRV", "Heart Rate Variability — Biến thiên nhịp tim"],
        ["IIR / FIR", "Infinite / Finite Impulse Response — Bộ lọc đáp ứng xung vô hạn / hữu hạn"],
        ["MIT-BIH", "Cơ sở dữ liệu loạn nhịp tim chuẩn quốc tế (Massachusetts Institute of Technology – Beth Israel Hospital)"],
        ["MWI", "Moving Window Integration — Tích phân cửa sổ trượt trong thuật toán Pan–Tompkins"],
        ["NSR", "Normal Sinus Rhythm — Nhịp xoang bình thường (60–100 BPM)"],
        ["PAC / APB", "Premature Atrial Contraction / Beat — Ngoại tâm thu nhĩ"],
        ["pNN50", "Tỷ lệ phần trăm các cặp khoảng RR liên tiếp chênh lệch tuyệt đối > 50 ms"],
        ["PPV (+P)", "Positive Predictive Value — Giá trị tiên đoán dương / Độ chính xác dương"],
        ["PVC", "Premature Ventricular Contraction — Ngoại tâm thu thất"],
        ["QRS", "Phức bộ sóng Q–R–S biểu diễn quá trình khử cực toàn bộ khối cơ tâm thất"],
        ["RMSE", "Root Mean Square Error — Sai số căn quân phương"],
        ["RMSSD", "Root Mean Square of Successive Differences — Căn quân phương hiệu hai khoảng RR kế tiếp"],
        ["SDNN", "Standard Deviation of NN/RR intervals — Độ lệch chuẩn khoảng RR"],
        ["Se", "Sensitivity (Recall) — Độ nhạy phát hiện đỉnh R"],
        ["SNR", "Signal-to-Noise Ratio — Tỷ số tín hiệu trên nhiễu (dB)"],
        ["SOS", "Second-Order Sections — Phân rã bộ lọc bậc cao thành chuỗi tầng bậc hai (Biquad)"],
        ["SQI", "Signal Quality Index — Chỉ số kiểm định chất lượng tín hiệu sinh học"],
        ["SVTA", "Supraventricular Tachyarrhythmia — Loạn nhịp nhanh trên thất"],
        ["TACHY", "Tachycardia — Nhịp tim nhanh (> 100 BPM lúc nghỉ)"],
        ["USART / VCP", "Universal Synchronous/Asynchronous Receiver-Transmitter / Virtual COM Port"],
    ]
    add_table_styled(
        doc,
        "Bảng giải nghĩa các từ viết tắt và ký hiệu chuyên ngành",
        ["Từ viết tắt", "Ý nghĩa tiếng Anh / Giải thích tiếng Việt"],
        abbr_rows,
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
        col_widths_in=[1.22, 5.28],
        font_pt=10.0,
        cell_pad_v=5,
        trailing_space=False,
    )

    # ==========================================================================
    # MỞ ĐẦU
    # ==========================================================================
    add_heading_1(doc, "MỞ ĐẦU", page_break_before=True)
    add_heading_2(doc, "1. Bối cảnh và tính cấp thiết của đề tài")
    add_body(
        doc,
        "Bệnh lý tim mạch hiện là một trong những nguyên nhân gây tử vong hàng đầu trên toàn cầu. Trong thực hành lâm sàng, điện tâm đồ (Electrocardiogram – ECG) là công cụ chẩn đoán không xâm lấn, chi phí thấp và giàu thông tin nhất để theo dõi hoạt động dẫn truyền điện học của tim. Tuy nhiên, tín hiệu ECG thu nhận thực tế có biên độ rất nhỏ (0,1 – 2,5 mV) và luôn bị suy giảm bởi nhiều nguồn nhiễu vật lý chồng lấp như trôi đường nền hô hấp (< 0,5 Hz), nhiễu lưới điện xoay chiều (50/60 Hz) và nhiễu điện cơ EMG (20 – 180 Hz). Việc phát hiện chính xác vị trí đỉnh R và phân loại kịp thời các rối loạn nhịp nguy hiểm như ngoại tâm thu thất (PVC) hay rung nhĩ (AFib) trên cả phần mềm máy tính lẫn phần cứng vi điều khiển công suất thấp là bài toán cốt lõi của kỹ thuật xử lý tín hiệu số (DSP) y sinh.",
    )
    add_heading_2(doc, "2. Mục tiêu đề tài")
    add_bullet(doc, "Xây dựng chuỗi lọc khử nhiễu ECG 3 tầng chuẩn hóa: ", "triệt tiêu hiệu quả trôi đường nền (High-pass 0,5 Hz), nhiễu lưới điện (Notch 50 Hz, Q = 30) và nhiễu cơ cao tần (Low-pass 40 Hz), đồng thời đối chiếu bản chất toán học giữa lọc không lệch pha trên PC và lọc nhân quả thời gian thực trên vi điều khiển.")
    add_bullet(doc, "Cài đặt thuật toán phát hiện đỉnh R Pan–Tompkins cải tiến: ", "đảm bảo độ chính xác cao trên các bản ghi lâm sàng đa bệnh lý và có cơ chế bảo vệ chống gai nhiễu biên độ lớn, mất tín hiệu tạm thời và mẫu khuyết NaN/Inf.")
    add_bullet(doc, "Thiết kế tầng kiểm định chất lượng (SQI) và bộ phân loại 5 phân nhóm bệnh lý: ", "phân biệt rõ nhịp xoang bình thường (NSR), nhịp chậm/nhanh (BRADY/TACHY), ngoại tâm thu thất (PVC), rung nhĩ (AFIB, bao gồm cả ca phối hợp AFIB + PVC) và ngoại tâm thu nhĩ (PAC), đồng thời chủ động từ chối tín hiệu nhiễu trắng (NOISY).")
    add_bullet(doc, "Xây dựng giao diện đồ họa PC GUI kết hợp đồng xử lý nhúng STM32F411RE HIL: ", "nạp linh hoạt tệp .csv, .txt, .mat bất kỳ; truyền luồng mẫu ECG thực tế xuống board NUCLEO-F411RE qua giao thức nhị phân UART2 (ECG2/RES2) để kiểm chứng tốc độ CPU thực tế bằng DWT->CYCCNT, tỷ lệ khớp đỉnh R và sai số RMSE.")
    add_heading_2(doc, "3. Phạm vi nghiên cứu và dữ liệu thực nghiệm")
    add_body(
        doc,
        "Đề tài tập trung xử lý tín hiệu ECG đơn chuyển đạo (chuyển đạo MLII trên chuẩn MIT-BIH Arrhythmia Database). Toàn bộ kho dữ liệu được tổ chức khoa học thành 6 thư mục con trong project_cuoi_ki/data/: 6 bản ghi tổng hợp chuẩn hóa có chèn đầy đủ 3 nguồn nhiễu, 3 bản ghi kiểm tra chịu nhiễu MIT-BIH Noise Stress Test (118e24, 118e12, 118e00 dài 120 s/bản ghi), 24 bản ghi lâm sàng dài 30 s (10.800 mẫu, tổng cộng 968 nhịp gán nhãn bác sĩ) trích từ mitdb-1.0.0 chia đều vào 5 nhóm bệnh lý, 1 bản ghi PhysioNet Challenge 2017 (.mat ở f_s = 300 Hz) và 21 đoạn bản ghi mù độc lập cắt cố định tại phút 5, 15, 25 trên 7 bệnh nhân chưa dùng khi tinh chỉnh luật.",
    )
    add_heading_2(doc, "4. Những đóng góp chính và bố cục báo cáo")
    add_body(
        doc,
        "Báo cáo được tổ chức thành 5 phần chính, phần Tài liệu tham khảo và 3 Phụ lục mã nguồn firmware: Phần 1 trình bày cơ sở lý thuyết điện sinh lý, bộ lọc IIR Biquad, FFT, Pan–Tompkins, HRV và đặc trưng 5 nhóm bệnh; Phần 2 phân tích kiến trúc lai PC–STM32, thiết kế lọc, cực–không, độ trễ nhóm, máy trạng thái luồng mẫu, cây phân loại và giao thức ECG2/RES2; Phần 3 mô tả chi tiết quy trình triển khai phần mềm PC, cấu hình STM32CubeIDE, đóng gói Biquad C thuần và kiểm thử hồi quy; Phần 4 đánh giá định lượng toàn diện trên 24 bản ghi MIT-BIH, Noise Stress Test, 21 đoạn kiểm định mù và thực nghiệm HIL thực tế trên NUCLEO-F411RE; Phần 5 tổng kết kết quả, phân tích trung thực các hạn chế và đề xuất hướng phát triển tiếp theo.",
    )

    # ==========================================================================
    # PHẦN 1: CƠ SỞ LÝ THUYẾT
    # ==========================================================================
    add_heading_1(doc, "PHẦN 1: CƠ SỞ LÝ THUYẾT", page_break_before=True)

    add_heading_2(doc, "1.1. Cơ chế điện sinh lý tim và cấu trúc tín hiệu điện tâm đồ (ECG)")
    add_body(
        doc,
        "Tim người hoạt động như một máy bơm cơ – điện tự động được điều khiển bởi hệ thống dẫn truyền chuyên biệt. Mỗi chu chuyển tim bắt đầu từ xung phát nhịp tự nhiên tại nút xoang nhĩ (Sinoatrial – SA node) nằm ở thành trên tâm nhĩ phải. Xung điện lan truyền qua hai tâm nhĩ làm cơ nhĩ co bóp (tạo ra sóng P trên bề mặt da), sau đó hội tụ về nút nhĩ thất (Atrioventricular – AV node). Tại nút AV, xung điện được giữ chậm lại khoảng 100–120 ms (tạo nên đoạn đẳng điện PR) để máu từ nhĩ đổ đầy xuống thất, trước khi phóng nhanh qua bó His, hai nhánh phải – trái và mạng lưới sợi Purkinje để khử cực đồng loạt khối cơ tâm thất (tạo ra phức bộ QRS có biên độ lớn và sườn dốc đứng). Cuối cùng, khối cơ thất tái phân cực trở về trạng thái nghỉ thông qua đoạn ST và sóng T.",
    )
    add_body(
        doc,
        "Khác với tín hiệu quang học PPG (Photoplethysmography) chỉ đo gián tiếp biến thiên thể tích máu ngoại vi ở tần số thấp 0,7–3,5 Hz, tín hiệu điện tâm đồ (ECG) phản ánh trực tiếp hoạt động dẫn truyền điện học của từng buồng tim nên giàu thông tin hình thái và yêu cầu băng thông xử lý rộng hơn nhiều (0,5–40 Hz cho theo dõi loạn nhịp). Bảng 1 tổng hợp thông số sinh lý và miền tần số đặc trưng của từng thành phần sóng ECG.",
    )
    add_table_styled(
        doc,
        "Bảng 1. Thông số sinh lý điện học và dải tần số đặc trưng của các thành phần sóng ECG",
        ["Thành phần sóng", "Nguồn gốc điện sinh lý", "Biên độ điển hình", "Thời gian chuẩn", "Dải tần năng lượng"],
        [
            ["Sóng P", "Khử cực cơ tâm nhĩ phải và trái", "0,10 – 0,25 mV", "80 – 110 ms", "0,5 – 10 Hz"],
            ["Khoảng PR", "Thời gian truyền từ nhĩ qua nút AV tới bó His", "Đẳng điện (~0 mV)", "120 – 200 ms", "—"],
            ["Phức bộ QRS", "Khử cực nhanh toàn bộ khối cơ tâm thất", "0,80 – 2,50 mV", "60 – 110 ms (< 120 ms)", "5 – 25 Hz (đỉnh 10–15 Hz)"],
            ["Đoạn ST", "Giai đoạn khử cực hoàn toàn trước tái cực thất", "Đẳng điện (~0 mV)", "80 – 120 ms", "0,5 – 5 Hz"],
            ["Sóng T", "Tái cực khối cơ tâm thất", "0,10 – 0,50 mV", "120 – 160 ms", "1 – 7 Hz"],
        ],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
        col_widths_in=[1.10, 2.00, 1.05, 1.15, 1.20],
        font_pt=9.2,
    )
    add_body(
        doc,
        "Khi lấy mẫu tín hiệu ECG liên tục x(t) ở tần số lấy mẫu f_s (Hz), khoảng thời gian giữa hai mẫu liên tiếp là T_s = 1/f_s. Theo định lý lấy mẫu Nyquist–Shannon, tần số lấy mẫu phải thỏa mãn f_s > 2·f_max để tránh hiện tượng chồng phổ (aliasing). Cơ sở dữ liệu chuẩn quốc tế MIT-BIH Arrhythmia Database lựa chọn f_s = 360 Hz (T_s ≈ 2,778 ms, tần số Nyquist f_N = 180 Hz), cho phép mô tả một phức bộ QRS rộng 80 ms bằng khoảng 29 điểm mẫu rời rạc, đảm bảo định vị đỉnh R với độ phân giải thời gian dưới 3 ms. Từ chuỗi chỉ số mẫu đỉnh R {r₁, r₂, ..., r_M}, chuỗi khoảng cách nhịp – nhịp (RR tachogram) và nhịp tim trung bình (BPM) được tính bởi:",
    )
    add_eq_rr_bpm(doc)

    add_heading_2(doc, "1.2. Mô hình toán học các nguồn nhiễu và chỉ số đánh giá tín hiệu")
    add_body(
        doc,
        "Tín hiệu ECG số hóa thu nhận được x_raw[n] là tổng chồng chất của tín hiệu tim thuần khiết s_ecg[n] với ba thành phần nhiễu vật lý độc lập và thành phần một chiều V_DC:",
    )
    add_eq_noise_model(doc)
    add_table_styled(
        doc,
        "Bảng 2. Đặc tính phổ và tác hại gây lỗi của các nguồn nhiễu đặc trưng trong xử lý ECG",
        ["Nguồn nhiễu", "Cơ chế phát sinh vật lý", "Dải tần số", "Ảnh hưởng trực tiếp tới thuật toán DSP"],
        [
            ["Thành phần DC & Trôi đường nền w_bw[n]", "Chuyển động hô hấp lồng ngực, thay đổi thế phân cực da – gel điện cực", "0 – 0,5 Hz", "Làm lệch đường đẳng điện, gây bão hòa ngưỡng phát hiện đỉnh R và làm méo phổ FFT ở các bin tần số gần 0 Hz"],
            ["Nhiễu lưới điện xoay chiều w_pl[n]", "Ghép điện dung và cảm ứng từ trường từ dây dẫn điện dân dụng 220V/50Hz (hoặc 120V/60Hz)", "50 Hz (hoặc 60 Hz) và các hài", "Tạo dao động sin đều đặn phủ lên sóng P và đoạn ST, làm sai lệch phép đo tương quan hình thái sóng P"],
            ["Nhiễu điện cơ w_emg[n] & Nhiễu chuyển động", "Hoạt động điện thế co cơ vân (cơ ngực, cơ tay) và va chạm dây dẫn điện cực", "20 – 180 Hz (trải rộng băng tần)", "Sinh ra các gai nhọn đạo hàm lớn dễ gây báo động giả (FP) hoặc kéo vọt ngưỡng thích nghi SPKI"],
        ],
        col_widths_in=[1.45, 1.85, 1.15, 2.05],
        font_pt=10.0,
    )
    add_body(
        doc,
        "Lưu ý quan trọng về thực tiễn dữ liệu: tại Việt Nam và châu Âu, lưới điện dân dụng có tần số 50 Hz nên bộ lọc Notch của hệ thống được thiết kế ở f₀ = 50 Hz. Trong khi đó, các bản ghi MIT-BIH Arrhythmia Database thu tại Hoa Kỳ (Boston) nên nhiễu lưới thực tế (nếu tồn tại) nằm ở 60 Hz. Hệ thống vẫn cho phép thay đổi tham số notch_hz trong FilterConfig (app/dsp_pipeline.py) để thích nghi linh hoạt theo khu vực địa lý.",
    )

    add_heading_2(doc, "1.3. Lý thuyết thiết kế bộ lọc số IIR Biquad, lọc không lệch pha và phổ FFT")
    add_heading_3(doc, "a) Thiết kế bộ lọc Butterworth và Notch IIR qua phép biến đổi song tuyến tính")
    add_body(
        doc,
        "Bộ lọc tương tự Butterworth bậc N có đặc tính biên độ phẳng tối đa (maximally flat) trong dải thông với bình phương đáp ứng biên độ |H_a(jΩ)|² = 1 / [1 + (Ω/Ω_c)^(2N)]. Để chuyển sang bộ lọc số H(z) ổn định mà không bị chồng phổ, phép biến đổi song tuyến tính (Bilinear Transform) ánh xạ toàn bộ trục ảo jΩ của mặt phẳng s lên vòng tròn đơn vị e^(jω) của mặt phẳng z kèm bước tiền uốn tần số (pre-warping):",
    )
    add_eq_bilinear(doc)
    add_body(
        doc,
        "Đối với nhiễu lưới điện đơn tần f₀ = 50 Hz, bộ lọc chắn dải hẹp IIR Notch bậc hai đặt cặp điểm không (zeros) nằm ngay trên vòng tròn đơn vị tại góc ω₀ = 2π·f₀/f_s để triệt tiêu hoàn toàn tần số f₀, đồng thời đặt cặp điểm cực (poles) nằm sát phía trong vòng tròn đơn vị ở bán kính r ≈ 1 − π·f₀/(Q_c·f_s) (với hệ số phẩm chất Q_c = 30, tương ứng độ rộng dải chắn −3 dB chỉ Δf = f₀/Q_c ≈ 1,67 Hz) nhằm khôi phục nhanh biên độ ở các tần số lân cận:",
    )
    add_eq_notch(doc)

    add_heading_3(doc, "b) Phân rã Biquad Direct Form I, Transposed Direct Form II và lọc không lệch pha")
    add_body(
        doc,
        "Khi triển khai bộ lọc IIR bậc cao (ví dụ tổng hợp High-pass bậc 2 + Low-pass bậc 4 + Notch bậc 2 tương đương bậc 8) bằng dấu phẩy động 32-bit (float32) trên FPU của vi điều khiển STM32F411RE, việc nhân bung thành một đa thức mẫu số bậc 8 duy nhất sẽ khiến vị trí các cực cực kỳ nhạy với sai số làm tròn hệ số (đặc biệt với cực tần số thấp 0,5 Hz nằm rất sát điểm z = 1). Do đó, hàm truyền được tách thành chuỗi K khối bậc hai nối tiếp (Biquad / SOS):",
    )
    add_eq_biquad_tf(doc)
    add_body(doc, "Đồ án sử dụng đồng thời hai cấu trúc hiện thực hóa tầng Biquad tiêu chuẩn trên vi điều khiển:")
    add_bullet(doc, "Cấu trúc Direct Form I (dùng trong ecg_biquad.h cho chuỗi lọc 3 tầng): ", "sử dụng 4 biến trạng thái {x[n−1], x[n−2], y[n−1], y[n−2]} mỗi tầng và tương thích trực tiếp định dạng mảng hệ số {b0, b1, b2, −a1, −a2} của ARM CMSIS-DSP:")
    add_eq_biquad_diff(doc)
    add_bullet(doc, "Cấu trúc Transposed Direct Form II (dùng trong ecg_detect.c cho bộ lọc thông dải 5–15 Hz): ", "chỉ cần 2 thanh ghi trạng thái {w₁, w₂} mỗi tầng và có tính chất số học tốt hơn đối với phép cộng dồn dấu phẩy động float32:")
    add_eq_df2t(doc)
    add_body(
        doc,
        "Sự khác biệt toán học căn bản giữa hai phương thức thực thi bộ lọc trên PC và trên vi điều khiển nhúng nằm ở đáp ứng pha:",
    )
    add_bullet(
        doc,
        "Lọc nhân quả một chiều (Causal Filtering – dùng trên STM32F411RE): ",
        "đáp ứng tần số là H(e^(jω)) = |H(e^(jω))|·e^(jφ(ω)), có độ trễ nhóm τ_g(ω) = −dφ(ω)/dω phụ thuộc phi tuyến vào tần số. Ưu điểm tuyệt đối là chỉ cần mẫu hiện tại x[n] và trạng thái quá khứ hữu hạn, cho phép chạy trực tuyến thời gian thực từng mẫu; nhược điểm là các thành phần tần số khác nhau trong phức bộ QRS bị trễ không đều, sinh ra hiện tượng võng pha nhẹ (undershoot) ngay sau sườn dốc xuống của sóng R.",
    )
    add_bullet(
        doc,
        "Lọc hai chiều không lệch pha (Zero-phase sosfiltfilt – dùng trên PC): ",
        "sau khi lọc xuôi thu được v[n], thuật toán đảo ngược trục thời gian lọc lần hai để thu được đầu ra có biến đổi Fourier Y(e^(jω)) = H(e^(jω))·H*(e^(jω))·X(e^(jω)) = |H(e^(jω))|²·X(e^(jω)). Pha tổng hợp triệt tiêu hoàn toàn φ_eff(ω) ≡ 0 tại mọi tần số và độ suy giảm dải chắn tăng gấp đôi (ví dụ Butterworth bậc 4 trở thành tương đương bậc 8 về biên độ), giữ nguyên hình dạng đối xứng của sóng P–QRS–T nhưng đòi hỏi phải có sẵn toàn bộ bản ghi trong bộ nhớ.",
    )

    add_heading_3(doc, "c) Phân tích phổ biên độ bằng Real FFT và cửa sổ Hanning")
    add_body(
        doc,
        "Do khung tín hiệu hữu hạn N mẫu không chứa một số nguyên lần chu kỳ của mọi thành phần tần số, phép cắt khung trực tiếp (cửa sổ chữ nhật) gây hiện tượng rò rỉ phổ với búp phụ cao −13 dB. Hệ thống khử trung bình DC rồi nhân tín hiệu với cửa sổ Hanning nhằm hạ búp phụ xuống −31 dB trước khi tính biến đổi Real FFT một phía cho N/2 + 1 điểm tần số f_k = k·f_s/N (0 ≤ f_k ≤ f_s/2) và chuẩn hóa biên độ:",
    )
    add_eq_fft_hanning(doc)

    add_heading_2(doc, "1.4. Thuật toán Pan–Tompkins, các chỉ số HRV và chuẩn đánh giá AAMI")
    add_body(
        doc,
        "Thuật toán Pan–Tompkins (1985) chuyển bài toán tìm đỉnh hình thái phức tạp thành bài toán phát hiện xung năng lượng độ dốc cao thông qua chuỗi 5 phép biến đổi nối tiếp:",
    )
    add_bullet(doc, "1. Lọc thông dải QRS (5 – 15 Hz): ", "sử dụng bộ lọc Butterworth thông dải bậc 2 (2 khối Biquad) nhằm tối đa hóa tỷ số SNR của phức bộ QRS, loại bỏ năng lượng sóng P, sóng T (1–5 Hz) và nhiễu cơ cao tần (> 20 Hz).")
    add_bullet(doc, "2. Toán tử vi phân rời rạc: ", "d[n] = y_bp[n] − y_bp[n−1] (trên luồng thời gian thực STM32) hoặc sai phân trung tâm np.gradient (trên PC), đóng vai trò bộ lọc thông cao làm nổi bật độ dốc sườn lên/xuống rất lớn của sóng R.")
    add_bullet(doc, "3. Bình phương phi tuyến: ", "s[n] = (d[n])² ≥ 0, khắc phục triệt để trường hợp chuyển đạo có phức bộ QRS âm sâu (sóng QS hoặc rS) và khuếch đại phi tuyến các thành phần độ dốc cao của QRS so với sóng T.")
    add_bullet(doc, "4. Tích phân cửa sổ trượt (Moving Window Integration – MWI): ", "m[n] = (1/L)·∑_{i=0}^{L-1} s[n−i]. Chiều dài cửa sổ L được chọn khớp với độ rộng tối đa của một phức bộ QRS sinh lý (~150 ms; ở f_s = 360 Hz tương ứng L = 54 mẫu). Nếu L quá lớn, sóng R và sóng T sẽ bị gộp chung; nếu L quá nhỏ, một phức bộ QRS rộng (như PVC) sẽ bị tách thành nhiều đỉnh phụ.")
    add_bullet(doc, "5. Ngưỡng thích nghi hai trạng thái & Thời gian trơ (Refractory Period): ", "duy trì hai biến ước lượng chạy theo thời gian thực gồm mức đỉnh tín hiệu SPKI và mức đỉnh nhiễu NPKI. Mỗi ứng viên cực đại cục bộ v trên đường MWI được phân loại bởi ngưỡng TH_I1:")
    add_eq_pan_tompkins_threshold(doc)
    add_body(
        doc,
        "Sau mỗi đỉnh R hợp lệ, bộ phát hiện khóa cứng trong khoảng thời gian trơ sinh lý 220 ms (79 mẫu ở 360 Hz) vì tế bào cơ tâm thất đang ở thời kỳ trơ tuyệt đối không thể khử cực lặp lại (tương ứng giới hạn nhịp tim sinh lý tối đa ~272 BPM). Từ chuỗi M đỉnh R, hệ thống tính 4 chỉ số biến thiên nhịp tim (HRV) chuẩn quốc tế (Task Force 1996):",
    )
    add_eq_hrv(doc)
    add_body(
        doc,
        "Trong đó SDNN và CV_RR đo tổng phương sai chu kỳ tim toàn bản ghi, còn RMSSD và pNN50 đo trực tiếp độ nhảy bậc đột ngột từ nhịp này sang nhịp kế tiếp – đây là hai chỉ số nhạy nhất để phát hiện loạn nhịp nhĩ và ngoại tâm thu.",
    )
    add_body(
        doc,
        "Để đánh giá khách quan chất lượng phát hiện đỉnh R theo tiêu chuẩn quốc tế ANSI/AAMI EC57 (dung sai khớp vị trí ±100 ms, tương ứng ±36 mẫu ở f_s = 360 Hz), chất lượng sóng lọc so với tham chiếu PC và mức cải thiện tín hiệu/nhiễu, báo cáo sử dụng các công thức định lượng:",
    )
    add_eq_metrics_aami(doc)
    add_body(
        doc,
        "Ngoài ra, hệ số tương quan Pearson r(u, v) giữa hai đoạn tín hiệu cùng chiều dài L là công cụ toán học nền tảng được sử dụng trong cả tầng kiểm định chất lượng tín hiệu SQI lẫn bước so sánh tương quan hình thái mẫu QRS và sóng P:",
    )
    add_eq_pearson_sqi(doc)

    add_heading_2(doc, "1.5. Phân tích chuyên sâu cơ chế bệnh sinh và dấu ấn DSP của 5 phân nhóm bệnh lý")
    add_body(
        doc,
        "Để xây dựng bộ phân loại giải thích được hoàn toàn về mặt y sinh và xử lý tín hiệu, dưới đây phân tích chi tiết cơ chế phát sinh và sự khác biệt định lượng giữa 5 phân nhóm bệnh lý được tổ chức trong hệ thống:",
    )
    add_heading_3(doc, "1) Nhóm 1 – Nhịp xoang bình thường (Normal Sinus Rhythm – NSR)")
    add_body(
        doc,
        "Xung phát nhịp khởi phát đều đặn từ nút xoang với tần số sinh lý lúc nghỉ từ 60 đến 100 BPM (khoảng RR từ 0,60 s đến 1,00 s) và dẫn truyền nguyên vẹn qua nút AV – bó His – mạng Purkinje. Dấu ấn DSP: chuỗi khoảng RR gần như phẳng (dao động hô hấp tự nhiên nhẹ với CV_RR < 8%, RMSSD thường 15–50 ms); phức bộ QRS hẹp (< 120 ms) và đồng dạng cao giữa mọi nhịp (tương quan chéo > 0,95); luôn có sóng P đồng nhất đi trước QRS (tương quan cửa sổ P r_P ≥ 0,60).",
    )
    add_heading_3(doc, "2) Nhóm 2 – Rối loạn tần số nhịp chậm và nhịp nhanh (Bradycardia & Tachycardia)")
    add_body(
        doc,
        "Đường dẫn truyền trong thất vẫn bình thường nên phức bộ QRS giữ nguyên dạng hẹp và đồng nhất, không xuất hiện nhịp ngoại tâm thu chen ngang, nhưng tốc độ phát xung thay đổi vượt ngưỡng sinh lý nghỉ: Nhịp chậm (BRADY) có tần số trung bình < 60 BPM (khoảng RR > 1,0 s, gặp ở suy nút xoang, block nhĩ thất hoặc vận động viên); Nhịp nhanh (TACHY) có tần số trung bình > 100 BPM (khoảng RR < 0,60 s, gặp trong nhịp nhanh xoang hoặc nhịp nhanh trên thất kịch phát). Trên phổ FFT, vạch tần số lặp nhịp cơ bản dịch xuống dưới 1,0 Hz (BRADY) hoặc vượt lên trên 1,67 Hz (TACHY).",
    )
    add_heading_3(doc, "3) Nhóm 3 – Ngoại tâm thu thất (Premature Ventricular Contraction – PVC)")
    add_body(
        doc,
        "Một ổ phát nhịp ngoại lai nằm trực tiếp trong cơ tâm thất kích hoạt khử cực sớm trước khi xung nút xoang kịp truyền xuống. Vì xung điện không đi theo hệ thống cáp cao tốc His–Purkinje mà phải lan truyền chậm từ tế bào cơ thất này sang tế bào cơ thất khác, nhịp PVC tạo ra ba dấu ấn DSP đặc trưng: (i) Đến sớm: RR_trước < 0,82·RR_nền (hoặc < 0,85·RR_sau); (ii) Nghỉ bù hoàn toàn (Compensatory Pause): xung xoang kế tiếp rơi vào thời kỳ trơ của thất nên bị chặn lại, tạo khoảng nghỉ dài (> 1,12·RR_nền) ngay sau nhịp PVC làm đồ thị RR có dạng răng cưa cao – thấp xen kẽ; (iii) Phức bộ QRS giãn rộng (> 120 ms, hoặc rộng gấp > 1,35× nhịp hẹp của chính bệnh nhân đó) và hình thái đảo ngược/dị dạng (hệ số tương quan hình thái r_QRS < 0,75 so với nhịp mẫu), khiến năng lượng phổ dịch chuyển về dải tần thấp 5–10 Hz.",
    )
    add_heading_3(doc, "4) Nhóm 4 – Rung nhĩ (Atrial Fibrillation – AFib)")
    add_body(
        doc,
        "Tâm nhĩ mất hoàn toàn sự chỉ huy của nút xoang; thay vào đó là hàng trăm vòng vào lại vi thể khử cực hỗn loạn ở tần số 350–600 lần/phút. Nút nhĩ thất (AV) đóng vai trò bộ lọc ngẫu nhiên chỉ cho một phần các xung này lọt xuống tâm thất theo những khoảng thời gian hoàn toàn bất quy tắc. Dấu ấn DSP: (i) Khoảng RR loạn nhịp tuyệt đối (irregularly irregular) xuyên suốt toàn bản ghi, kéo cả ba chỉ số biến thiên tăng vọt đồng thời (CV_RR > 16%, RMSSD > 85 ms, pNN50 > 50%); (ii) Mất hoàn toàn sóng P lặp lại trước QRS (tương quan cửa sổ sóng P sụt xuống r_P < 0,60), thay bằng sóng rung f lăn tăn có năng lượng ở dải 4–10 Hz; (iii) Xung sau khi qua nút AV vẫn đi theo bó His nên phức bộ QRS vẫn giữ dạng hẹp bình thường (trừ khi kèm ngoại tâm thu thất – ca phối hợp AFIB + PVC).",
    )
    add_heading_3(doc, "5) Nhóm 5 – Ngoại tâm thu nhĩ (Premature Atrial Contraction – PAC / APB)")
    add_body(
        doc,
        "Một ổ ngoại vị nằm ở mô tâm nhĩ phát xung sớm trước nút xoang. Điểm mấu chốt giúp phân biệt rạch ròi PAC với PVC trên tín hiệu DSP: nhịp PAC cũng đến sớm (RR_trước < 0,82·RR_nền làm CV_RR > 8% và tăng RMSSD cục bộ), nhưng sau khi kích hoạt nhĩ, xung điện vẫn đi qua nút AV và mạng Purkinje như bình thường để khử cực tâm thất, do đó phức bộ QRS của nhịp PAC vẫn hẹp (< 120 ms) và có hình dạng gần như trùng khít với nhịp xoang nền. Ngoài ra, xung nhĩ sớm thường xâm nhập và đặt lại (reset) chu kỳ nút xoang nên khoảng nghỉ sau PAC thường là nghỉ bù không hoàn toàn.",
    )
    add_table_styled(
        doc,
        "Bảng 3. Bảng đối chiếu tổng hợp sự khác biệt giữa 5 phân nhóm bệnh lý tim mạch trên 4 trục đặc trưng",
        ["Phân nhóm bệnh lý", "Tần số BPM", "Quy luật chuỗi RR & HRV", "Độ rộng & Tương quan QRS / P", "Đặc trưng phổ FFT"],
        [
            ["1. Bình thường (NSR)", "60 – 100", "Phẳng, rất đều (CV_RR < 8%, pNN50 thấp)", "QRS hẹp (<120 ms), r_QRS cao; sóng P đều (r_P ≥ 0,60)", "Vạch nhịp cơ bản 1,0–1,67 Hz rõ; phổ QRS 8–18 Hz"],
            ["2. Nhịp chậm / nhanh (BRADY / TACHY)", "< 60 hoặc > 100", "Đều đặn nhưng dịch mức nền RR (>1,0 s hoặc <0,6 s)", "QRS hẹp đồng nhất, không có nhịp ngoại vị sớm", "Đỉnh nhịp cơ bản dịch < 1,0 Hz hoặc > 1,67 Hz"],
            ["3. Ngoại tâm thu thất (PVC)", "Thay đổi", "Dạng răng cưa: RR ngắn (<0,82 nền) + Nghỉ bù dài (>1,12 nền)", "QRS giãn rộng (>120 ms hoặc >1,35× nền), dị dạng (r_QRS < 0,75)", "Năng lượng nhịp ngoại vị dịch về tần số thấp 5–10 Hz"],
            ["4. Rung nhĩ (AFIB)", "Thường nhanh / bất định", "Hỗn loạn toàn cục: CV_RR > 16%, RMSSD > 85 ms, pNN50 > 50%", "QRS hẹp bình thường nhưng mất sóng P (r_P < 0,60)", "Phổ nhịp trải rộng, có nền sóng rung f ở 4–10 Hz"],
            ["5. Ngoại tâm thu nhĩ (PAC)", "Bình thường / hơi tăng", "Có nhịp sụt RR sớm (<0,82 nền), nghỉ bù không hoàn toàn", "QRS vẫn hẹp và đồng dạng nhịp nền (khác biệt cốt lõi với PVC)", "Phổ năng lượng QRS giữ nguyên ở 8–18 Hz"],
        ],
        col_widths_in=[1.25, 0.90, 1.50, 1.55, 1.30],
        font_pt=10.0,
    )

    # ==========================================================================
    # PHẦN 2: PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG
    # ==========================================================================
    add_heading_1(doc, "PHẦN 2: PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG", page_break_before=True)

    add_heading_2(doc, "2.1. Kiến trúc lai PC GUI + STM32F411RE HIL và kiến trúc mô-đun phần mềm")
    add_body(
        doc,
        "Xuất phát từ yêu cầu đề tài (xây dựng ứng dụng khử nhiễu, phát hiện đỉnh R, chẩn đoán nhiều loại bệnh lý tim với giao diện GUI nạp file dữ liệu bất kỳ) kết hợp phần cứng sẵn có là kit NUCLEO-F411RE (lõi ARM Cortex-M4F tích hợp FPU), bài toán đặt ra là làm sao khai thác và kiểm chứng thực chất năng lực xử lý tín hiệu số của vi điều khiển khi không có cảm biến tương tự AD8232 gắn trực tiếp lên bệnh nhân.",
    )
    add_body(
        doc,
        "Trong công nghiệp thiết bị y tế, việc tự đo trên cơ thể sinh viên khỏe mạnh chỉ thu được duy nhất nhịp xoang bình thường (NSR), không bao giờ thu được các cơn rung nhĩ (AFib) hay ngoại tâm thu thất đa ổ (PVC) để kiểm thử thuật toán nhúng. Do đó, đồ án áp dụng kiến trúc kiểm thử Phần cứng trong vòng lặp (Hardware-in-the-Loop – HIL) chuẩn công nghiệp (Hình 1): máy tính PC đóng vai trò vừa là trạm phân tích chuẩn (Golden Reference bằng Python/SciPy float64), vừa là bộ phát tín hiệu bệnh nhân bơm trực tiếp các bản ghi lâm sàng MIT-BIH xuống chip STM32F411RE qua đường truyền nối tiếp USART2 (ST-LINK Virtual COM Port). Chip STM32F411RE thực thi độc lập chuỗi lọc Biquad và thuật toán Pan–Tompkins bằng phần cứng FPU float32, đo chính xác số chu kỳ lệnh tiêu tốn qua thanh ghi DWT->CYCCNT rồi trả kết quả về PC để so sánh chéo.",
    )
    add_figure(doc, fig1, "Hình 1. Sơ đồ khối kiến trúc hệ thống xử lý ECG lai PC GUI và đồng xử lý nhúng STM32F411RE HIL.", width_inches=4.95)
    add_body(
        doc,
        "Về mặt tổ chức phần mềm, mã nguồn được tách biệt rõ ràng thành các mô-đun độc lập theo nguyên lý trách nhiệm đơn lẻ (Hình 2): tầng ứng dụng PC (run_app.py, data_loader.py, dsp_pipeline.py, stm32_bridge.py, gui.py), tầng firmware nhúng thuần C (main.c, ecg_biquad.h, ecg_coeffs.h, ecg_detect.c/.h) và tầng công cụ sinh hệ số – trích xuất dữ liệu – kiểm thử hồi quy tự động.",
    )
    add_figure(doc, fig2, "Hình 2. Sơ đồ kiến trúc mô-đun phần mềm và luồng dữ liệu kết nối PC, Firmware STM32, Scripts và Tests.", width_inches=4.95)

    add_heading_2(doc, "2.2. Thiết kế chuỗi lọc khử nhiễu 3 tầng, phân tích cực–không và độ trễ nhóm")
    add_body(
        doc,
        "Chuỗi tiền xử lý khử nhiễu gồm tổng cộng 4 tầng Biquad bậc hai ghép nối tiếp (tương đương bộ lọc IIR bậc 8), cộng thêm 2 tầng Biquad thông dải 5–15 Hz nằm riêng bên trong bộ phát hiện đỉnh R. Các tần số cắt được lựa chọn chặt chẽ dựa trên Bảng 1 và Bảng 2: cắt dưới tại 0,5 Hz để bảo toàn đoạn ST và sóng T nhưng loại sạch trôi đường nền hô hấp (< 0,4 Hz); chắn dải hẹp tại 50 Hz (Q_c = 30, bề rộng −3 dB chỉ 1,67 Hz) để triệt tiêu nhiễu điện lưới; và cắt trên bằng Butterworth bậc 4 tại 40 Hz (−80 dB/decade) để loại bỏ nhiễu điện cơ EMG mà không làm suy giảm biên độ đỉnh R.",
    )
    add_figure(doc, fig3, "Hình 3. Đáp ứng biên độ tần số |H(f)| (dB) của từng khâu lọc và toàn chuỗi lọc ở f_s = 360 Hz.", width_inches=4.95)
    add_body(
        doc,
        "Hình 4 phân tích sâu tính ổn định và đặc tính pha của chuỗi lọc trên mặt phẳng z: (a) Toàn bộ các cặp cực đều nằm chặt bên trong vòng tròn đơn vị (|p| < 1), bảo đảm hệ thống ổn định BIBO tuyệt đối; đáng chú ý nhất là cặp cực của tầng High-pass 0,5 Hz nằm rất gần điểm z = 1 (bán kính r = 0,9938), lý giải vì sao bắt buộc phải dùng phân rã SOS thay vì đa thức bậc 8 trực tiếp để tránh tràn/sai số làm tròn float32. Đồng thời cặp zero của bộ lọc Notch 50 Hz nằm chính xác trên vòng tròn đơn vị tại góc ω₀ = ±50° (2π·50/360) tạo hốc suy giảm sâu vô hạn lý thuyết tại 50 Hz; (b) Độ trễ nhóm τ_g(f) của chuỗi lọc nhân quả 3 tầng trên STM32 đạt trung bình ~4,3 mẫu (≈ 12,0 ms) trong dải năng lượng QRS 5–15 Hz và tăng mạnh về phía tần số thấp dưới 3 Hz — đây chính là nguyên nhân vật lý sinh ra hiện tượng võng âm nhẹ sau đỉnh R và dịch pha sang phải quan sát được khi đối chiếu HIL ở Phần 4.",
    )
    add_figure(doc, fig4, "Hình 4. Giản đồ Cực–Không (Pole–Zero) mặt phẳng z và đặc tuyến độ trễ nhóm τ_g(f) của chuỗi lọc IIR nhân quả.", width_inches=4.95)
    add_body(
        doc,
        "Trên vi điều khiển STM32F411RE, hàm arm_biquad_cascade_df1_f32 (trong ecg_biquad.h) yêu cầu mảng hệ số mỗi khối bậc hai sắp xếp theo thứ tự {b0, b1, b2, −a1, −a2} (đảo dấu hai hệ số mẫu số so với chuẩn z-transform của SciPy). Bảng 4 liệt kê chính xác bộ hệ số float32 được sinh tự động bởi scripts/gen_coeffs.py và lưu cố định vào bộ nhớ Flash trong tệp stm32_firmware/ecg_coeffs.h.",
    )
    add_table_styled(
        doc,
        "Bảng 4. Hệ số bộ lọc số Biquad chuẩn hóa ở f_s = 360 Hz lưu trong Flash của STM32F411RE (ecg_coeffs.h)",
        ["Khối bộ lọc (Tầng)", "b0", "b1", "b2", "−a1 (CMSIS)", "−a2 (CMSIS)"],
        [
            ["High-pass 0,5 Hz (Bậc 2 – Tầng 1)", "+0,99384833", "−1,98769666", "+0,99384833", "+1,98765881", "−0,98773450"],
            ["Low-pass 40 Hz (Bậc 4 – Tầng 1)", "+0,00689040", "+0,01378080", "+0,00689040", "+0,96124534", "−0,25481668"],
            ["Low-pass 40 Hz (Bậc 4 – Tầng 2)", "+1,00000000", "+2,00000000", "+1,00000000", "+1,22962147", "−0,60515683"],
            ["Notch 50 Hz, Q=30 (Bậc 2 – Tầng 1)", "+0,98566310", "−1,26714406", "+0,98566310", "+1,26714406", "−0,97132620"],
            ["QRS Bandpass 5–15 Hz (Tầng 1)", "+0,00676541", "+0,01353083", "+0,00676541", "+1,79193383", "−0,84122206"],
            ["QRS Bandpass 5–15 Hz (Tầng 2)", "+1,00000000", "−2,00000000", "+1,00000000", "+1,91937262", "−0,92874465"],
        ],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.RIGHT] * 5,
        col_widths_in=[2.15, 0.87, 0.87, 0.87, 0.87, 0.87],
        font_pt=10.0,
    )
    add_figure(doc, fig5, "Hình 5. Hiệu quả thực tế của chuỗi lọc 3 tầng trên miền thời gian (a, b) và miền tần số FFT (c, d) với 01_normal_NSR.csv.", width_inches=4.78)
    add_figure(doc, fig5_gui, "Hình 6. Ảnh chụp trực tiếp phần mềm ECG DSP Analyzer chạy thật trên STM32 COM3 (01_normal_NSR.csv: 214,44 ms, khớp R: 100%, RMSE: 0,0662, PR ≈ 158 ms).", width_inches=4.75)

    add_heading_2(doc, "2.3. Thiết kế máy trạng thái Pan–Tompkins luồng mẫu (C nhúng) vs. Offline (PC)")
    add_body(
        doc,
        "Hình 7 minh họa thực tế 5 tầng biến đổi tín hiệu của thuật toán Pan–Tompkins trên bản ghi lâm sàng mit_106_PVC.csv (chứa xen kẽ các nhịp xoang hẹp và các nhịp ngoại tâm thu thất PVC giãn rộng). Bộ lọc thông dải 5–15 Hz kết hợp phép đạo hàm – bình phương nén phẳng gần như hoàn toàn sóng T biên độ lớn của nhịp PVC, chỉ giữ lại các gò năng lượng MWI sắc nét tương ứng 1–1 với từng phức bộ QRS.",
    )
    add_figure(doc, fig6, "Hình 7. Minh họa 5 bước biến đổi tín hiệu trung gian của thuật toán Pan–Tompkins trên bản ghi thực mit_106_PVC.csv.", width_inches=4.78)
    add_body(
        doc,
        "Để chạy trực tuyến từng mẫu trên STM32F411RE mà không cần lưu toàn bộ bản ghi vào RAM, mô-đun stm32_firmware/ecg_detect.c cài đặt cấu trúc máy trạng thái ecg_det_t hoàn toàn bằng C thuần (không phụ thuộc HAL hay CMSIS-DSP). Các tham số cốt lõi được định nghĩa chính xác trong ecg_detect.h gồm: DET_FS = 360 Hz, DET_MWI = 54 mẫu (150 ms), DET_REFRAC = 79 mẫu (220 ms), DET_SEARCH = 72 mẫu (200 ms quét ngược để bù trễ nhân quả của bộ lọc thông dải và cửa sổ MWI), DET_LEARN = 720 mẫu (2 giây đầu học ngưỡng), DET_HIST = 1024 mẫu (vòng đệm lịch sử tín hiệu đã lọc) và DET_MAXLEARN = 16 đỉnh ứng viên tối đa trong pha học. Bảng 5 đối chiếu chi tiết sự khác biệt thiết kế giữa nhánh PC và nhánh STM32.",
    )
    add_table_styled(
        doc,
        "Bảng 5. So sánh thiết kế chi tiết thuật toán Pan–Tompkins giữa nhánh PC (offline) và STM32 (luồng mẫu)",
        ["Thành phần / Cơ chế", "Nhánh PC (app/dsp_pipeline.py)", "Nhánh STM32 (stm32_firmware/ecg_detect.c)"],
        [
            ["Lọc thông dải QRS 5–15 Hz", "Butterworth bậc 2, lọc hai chiều sosfiltfilt (float64)", "Butterworth bậc 2, Transposed DF-II nhân quả (float32)"],
            ["Toán tử đạo hàm", "Sai phân trung tâm np.gradient(bp)", "Sai phân lùi 2 điểm: y_bp[n] − y_bp[n−1]"],
            ["Tích phân cửa sổ trượt (MWI)", "Tích chập đối xứng mode='same', L = 54 mẫu (150 ms)", "Vòng đệm trượt sq[54], độ trễ nhân quả ~L/2"],
            ["Khởi tạo ngưỡng SPKI / NPKI", "Toàn bản ghi: SPKI = median(MWI[cand]), NPKI = p40", "2 giây đầu (720 mẫu): insertion sort, SPKI = phân vị 75"],
            ["Tinh chỉnh cực trị đỉnh R", "Cửa sổ đối xứng ±75 ms quanh đỉnh MWI", "Quét ngược DET_SEARCH = 72 mẫu (200 ms) trước đỉnh MWI"],
            ["Xử lý cực tính âm (sóng QS)", "So sánh phân vị p99 và p1 toàn bản ghi (hệ số 1,25)", "So sánh cục bộ |x[lo]| > 1,25·|x[hi]| trong từng cửa sổ"],
            ["Chặn xung nhiễu & Phục hồi", "Chặn trần 3,0·SPKI; Search-back 1,66·RR; lọc gai > 3,5× median", "Chặn trần 3,0·SPKI; Search-back 1,66·RR (lưu 8 RR); mất tín hiệu > 3 s hạ 50% SPKI mỗi giây"],
            ["Bộ nhớ đệm yêu cầu", "O(N) — toàn bộ bản ghi trong RAM máy tính", "Cố định O(1) — vòng đệm hist[1024] + sq[54]"],
        ],
        col_widths_in=[1.65, 2.35, 2.50],
        font_pt=10.0,
    )

    add_heading_2(doc, "2.4. Thiết kế kiểm định chất lượng tín hiệu (SQI) và cây quyết định 5 nhóm bệnh")
    add_body(
        doc,
        "Một điểm yếu phổ biến của các ứng dụng phân tích ECG đơn giản là khi đưa vào tín hiệu nhiễu trắng hoặc tuột điện cực, các gai nhiễu ngẫu nhiên có khoảng cách không đều sẽ bị chẩn đoán nhầm thành Rung nhĩ (AFib). Do đó, app/dsp_pipeline.py xây dựng tầng tiền xử lý bền vững (nội suy tuyến tính các mẫu NaN/Inf, lọc bỏ gai biên độ cực đại > 3,5× trung vị khi bản ghi có ≥ 5 đỉnh) và tầng Kiểm định chất lượng tín hiệu (beat_similarity) đứng chắn ngay trước bộ phân loại:",
    )
    add_bullet(doc, "Tầng kiểm định SQI (NOISY): ", "cắt toàn bộ các nhịp tim quanh đỉnh R trong cửa sổ [−250 ms, +400 ms] (giới hạn tối đa 200 nhịp phân bố đều trên bản ghi dài để đảm bảo tốc độ), tính ma trận hệ số tương quan Pearson giữa mọi cặp nhịp. Với mỗi nhịp, tìm hệ số tương quan cao nhất với một nhịp khác; nếu trung vị của độ tương quan này < 0,90, hệ thống lập tức trả về mã NOISY và cảnh báo kiểm tra điện cực hoặc tần số lấy mẫu.")
    add_bullet(doc, "Hai phương pháp đo độ rộng phức bộ QRS bổ trợ nhau: ", "(1) Hàm estimate_qrs_widths_ms đo khoảng thời gian biên độ vượt 15% đỉnh R so với đường nền trung vị cục bộ ±200 ms (cộng bù lề 18 ms, giới hạn 55–220 ms) làm chỉ số hình thái tương đối bền vững cho luật phân loại; (2) Hàm measure_qrs_duration_ms từ đỉnh R quét ra hai phía trên đạo hàm |dx/dt| đến khi độ dốc giảm xuống dưới 7% độ dốc cực đại liên tục trong 16 ms để hiển thị thời gian QRS sinh lý (ms) lên giao diện GUI.")
    add_bullet(doc, "Trích xuất tương quan mẫu QRS (r_QRS), sóng P (r_P) và nhịp PVC hẹp: ", "hàm beat_features xây dựng mẫu nhịp chuẩn (template) từ trung vị các nhịp không đến sớm (early ≥ 0,85), từ đó tính hệ số tương quan từng nhịp trên cửa sổ QRS [−100 ms, +150 ms] (bắt nhịp dị dạng r_QRS < 0,75) và cửa sổ tiền tâm thu [−250 ms, −60 ms] (đánh giá độ lặp lại sóng P: p_consistency = median(r_P); nếu < 0,60 chứng tỏ mất sóng P xoang). Khi bản ghi đã được kết luận là PVC, hàm find_early_odd_beats tiếp tục đánh dấu bổ sung các nhịp đến sớm (< 0,80·p75(RR)) có hình dạng khác nhịp nền (r < 0,80) bằng tam giác cam trên đồ thị.")
    add_bullet(doc, "Xử lý ca bệnh phối hợp Rung nhĩ kèm Ngoại tâm thu thất (AFIB + PVC): ", "khi phát hiện tỷ lệ nhỏ nhịp PVC giãn rộng (2 nhịp ≤ số nhịp PVC ≤ 10% tổng số nhịp), thuật toán loại bỏ các khoảng RR kề sát nhịp PVC rồi kiểm tra phần chuỗi RR nền còn lại (khi còn ≥ 12 khoảng RR và ≥ 8 bước liên tiếp): nếu phần còn lại vẫn hỗn loạn (CV_RR > 16%, pNN50 > 50%) và mất sóng P (r_P < 0,60), hệ thống chẩn đoán chính xác 'Rung nhĩ (AFib), có ngoại tâm thu thất' và chỉ đánh dấu tam giác cam đúng vào các nhịp PVC.")
    add_table_styled(
        doc,
        "Bảng 6. Tổng hợp các ngưỡng định lượng của tầng SQI và cây quyết định phân loại trong app/dsp_pipeline.py",
        ["Thứ tự ưu tiên", "Điều kiện định lượng trong mã nguồn", "Nhãn xuất ra", "Cơ sở sinh lý / Ý nghĩa DSP"],
        [
            ["0. Dữ liệu ít", "Số đỉnh R < 3 hoặc số khoảng RR < 2", "UNKNOWN", "Không đủ chu kỳ tim để ước lượng BPM/HRV"],
            ["1. SQI nhiễu", "median(max_j≠i r(beat_i, beat_j)) < 0,90", "NOISY", "Từ chối nhiễu trắng / tuột điện cực không có lặp hình thái"],
            ["2. AFIB + PVC", "2 ≤ PVC ≤ 10% nhịp; RR nền: CV_RR > 16%, pNN50 > 50% & r_P < 0,60", "AFIB (+PVC)", "Tách riêng nhịp PVC thưa khỏi nền loạn nhịp hoàn toàn"],
            ["3. PVC", "≥ 2 nhịp rộng (≥ max(90, 1,35·QRS_p25) ms & RR_trước < 0,85·RR_sau) hoặc ≥ 2 nhịp early < 0,85 & r_QRS < 0,75 hoặc 1 PVC & pNN50 < 65%", "PVC", "Ổ ngoại vị thất: đến sớm, nghỉ bù, QRS rộng hoặc dị dạng"],
            ["4. AFIB", "CV_RR > 16%, RMSSD > 85 ms, pNN50 > 50% & r_P < 0,60", "AFIB", "Loạn nhịp hoàn toàn xuyên suốt bản ghi và mất sóng P"],
            ["5. PAC", "≥ 1 nhịp đến sớm (RR_trước < 0,82·RR_nền), QRS hẹp & CV_RR > 8%", "PAC", "Ổ ngoại vị nhĩ: đến sớm nhưng dẫn truyền thất bình thường"],
            ["6. Tần số nhịp", "BPM < 60 → BRADY | BPM > 100 → TACHY | còn lại → NSR", "BRADY / TACHY / NSR", "Nhịp đều, phân tầng theo giới hạn tần số sinh lý lúc nghỉ"],
        ],
        col_widths_in=[1.05, 2.38, 1.22, 1.85],
        font_pt=10.0,
        cell_pad_v=26,
    )
    add_bullet(
        doc,
        "Phát hiện sóng P bằng nhịp mẫu trung vị để phân biệt nguồn gốc xoang vs. SVT: ",
        "hàm detect_p_wave_features xây dựng nhịp mẫu trung vị (median ensemble template) từ các nhịp đều (early ≥ 0,85) để nâng SNR sóng P theo hệ số ≈ √M, lọc mượt nhẹ 15 Hz và tìm trên cửa sổ thích nghi W_P = [max(−0,24 s, −0,44·RR_nền), −0,055 s]. Hệ thống kết hợp hai nhánh: (i) Nhánh tách biệt ('peak') dùng độ nổi prominence ≥ 3,5% biên độ R, SNR_P ≥ 2,0 (theo MAD giữa các nhịp), r_P ≥ 0,65 và PR ∈ [95, 230] ms; (ii) Nhánh vai P-trên-T ('shoulder') dùng độ cong âm −d²/dt² trên sườn xuống sóng T khi nhịp nhanh (RR < 0,58 s) giúp nhận diện đúng nhịp nhanh xoang (như 03_sinus_tachycardia.csv @ 123,9 BPM) đồng thời gắn cờ nghi SVT khi mất sóng P (Hình 8).",
    )
    add_figure(doc, fig_pwave, "Hình 8. Minh họa thuật toán phát hiện sóng P trên nhịp mẫu trung vị: (a) Nhanh xoang P tách biệt; (b) Nhanh xoang vai P-trên-T; (c) SVT mất sóng P; (d) Rung nhĩ mất sóng P.", width_inches=4.80)
    add_figure(doc, fig7, "Hình 9. Lưu đồ thuật toán kiểm định chất lượng SQI và cây quyết định phân loại 5 nhóm bệnh lý tim mạch.", width_inches=4.78)

    add_heading_2(doc, "2.5. Giao thức nhị phân UART HIL (ECG2/RES2) và phân bổ bộ nhớ STM32F411RE")
    add_body(
        doc,
        "Trong quá trình phát triển, firmware đã được nâng cấp từ phiên bản nguyên mẫu v1 (main_ecg_hil.c, giao thức ECG1/RES1 — lọc theo từng khung 512 mẫu độc lập và ước lượng ngưỡng cục bộ bằng 0,25·max(MWI)) lên phiên bản hoàn chỉnh v2 (main.c, giao thức ECG2/RES2). Ở phiên bản v2, toàn bộ thanh ghi trạng thái bộ lọc Biquad và máy trạng thái Pan–Tompkins được bảo toàn liên tục xuyên suốt các khung 512 mẫu, giúp xử lý chính xác các bản ghi dài 30 s – 120 s (10.800 – 43.200 mẫu) như một luồng tín hiệu vô hạn, đồng thời bổ sung các cờ bit điều khiển bật/tắt độc lập từng khâu lọc, cờ Reset đầu file (0x40) và cờ Flush ứng viên cuối file (0x80). Trước khi truyền, app/stm32_bridge.py tự động nội suy đa pha (resample_poly) bản ghi đầu vào về đúng tần số thiết kế 360 Hz của bộ lọc nhúng (nếu file gốc có f_s khác 360 Hz) và khử thành phần DC.",
    )
    add_table_styled(
        doc,
        "Bảng 7. Đặc tả chi tiết khung truyền nhị phân Little-Endian ECG2 / RES2 (USART2 115200 bps, 8N1)",
        ["Hướng", "Offset", "Tên trường", "Kiểu dữ liệu", "Chi tiết chức năng và quy ước bit"],
        [
            ["PC → STM32", "0..3", "magic", "char[4]", "Hằng số 'ECG2' (0x45, 0x43, 0x47, 0x32) nhận diện đầu khung"],
            ["PC → STM32", "4..5", "n_samples", "uint16_t", "Số mẫu thực tế trong khung (1 ≤ N ≤ 512)"],
            ["PC → STM32", "6", "flags", "uint8_t", "Bit 0 (0x01): HP 0,5Hz | Bit 1 (0x02): LP 40Hz | Bit 2 (0x04): Notch 50Hz | Bit 6 (0x40): Reset DSP đầu file | Bit 7 (0x80): Flush ứng viên cuối file"],
            ["PC → STM32", "7..7+4N", "rx_samples", "float32[N]", "Mảng N mẫu ECG dấu phẩy động IEEE-754 32-bit"],
            ["STM32 → PC", "0..3", "magic", "char[4]", "Hằng số 'RES2' xác nhận phản hồi hợp lệ"],
            ["STM32 → PC", "4..5", "n_samples", "uint16_t", "Số mẫu đã lọc trả về (khớp đúng N)"],
            ["STM32 → PC", "6..9", "exec_us", "uint32_t", "Thời gian CPU thực thi DSP (µs) = (DWT->CYCCNT − t0) / 84"],
            ["STM32 → PC", "10..10+4N", "filt_samples", "float32[N]", "Mảng N mẫu sau chuỗi lọc Biquad float32"],
            ["STM32 → PC", "10+4N..+2", "num_peaks (K)", "uint16_t", "Số đỉnh R phát hiện thêm trong khung hiện tại (0 ≤ K ≤ 32)"],
            ["STM32 → PC", "12+4N..+4K", "peak_buf", "uint32[K]", "Chỉ số mẫu toàn cục tính từ đầu bản ghi của từng đỉnh R"],
        ],
        col_aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        col_widths_in=[0.95, 0.78, 1.00, 0.87, 2.90],
        font_pt=10.0,
    )
    add_table_styled(
        doc,
        "Bảng 8. Phân bổ bộ nhớ SRAM tĩnh và cấu hình ngoại vi trên STM32F411RET6 (128 KB SRAM, 512 KB Flash)",
        ["Thành phần / Ngoại vi", "Cấu hình / Kích thước", "Dung lượng / Thông số", "Ghi chú kỹ thuật"],
        [
            ["rx_samples & filt_samples", "2 × float32[512]", "4.096 Byte (4,00 KB)", "Cấp phát tĩnh (static), không dùng malloc tránh phân mảnh"],
            ["Cấu trúc ecg_det_t", "hist[1024] (4.096 B) + sq[54] (216 B) + sq_sum (4 B) + learn[16] (128 B) + trạng thái", "4.544 Byte (4,44 KB)", "Tổng trượt O(1) tái đồng bộ mỗi 54 mẫu chống trôi float32"],
            ["Bộ đệm đỉnh peak_buf", "uint32_t[32]", "128 Byte", "Tối đa 32 đỉnh R/khung 512 mẫu (dư > 10× sinh lý)"],
            ["Trạng thái Biquad (st_hp/lp/notch)", "float32[4 + 8 + 4] + 3 struct", "100 Byte", "Lưu x[n−1], x[n−2], y[n−1], y[n−2] xuyên suốt các khung"],
            ["Header/Response (hdr[7], resp[10])", "uint8_t[17]", "17 Byte", "Đóng gói khung UART2 ECG2 / RES2"],
            ["Tổng SRAM khối DSP", "Chiếm ~6,9% tổng SRAM", "~8,89 KB / 128 KB", "Còn dư ~119 KB SRAM cho RTOS hoặc TinyML nhúng"],
            ["Xung nhịp hệ thống & FPU", "HSI 16 MHz → PLL 84 MHz", "FPv4-SP-D16 (hard ABI)", "Thực thi phép nhân–cộng float32 đơn chu kỳ"],
            ["USART2 & ST-LINK VCP", "PA2 (TX), PA3 (RX), 8N1", "115200 bps", "1 khung 512 mẫu (2.055 B đi + 2.060 B về) mất ~357 ms truyền dây, CPU chỉ mất ~24,6 ms tính toán"],
        ],
        col_widths_in=[1.65, 1.55, 1.25, 2.05],
        font_pt=10.0,
    )

    # ==========================================================================
    # PHẦN 3: TRIỂN KHAI PHẦN MỀM, FIRMWARE VÀ KIỂM THỬ HỆ THỐNG
    # ==========================================================================
    add_heading_1(doc, "PHẦN 3: TRIỂN KHAI PHẦN MỀM, FIRMWARE VÀ KIỂM THỬ HỆ THỐNG", page_break_before=True)

    add_heading_2(doc, "3.1. Tổ chức cây thư mục mã nguồn và xây dựng kho dữ liệu 5 bệnh lý từ mitdb-1.0.0")
    add_body(
        doc,
        "Để phục vụ thuận tiện cho việc thử nghiệm, kiểm định và trình diễn trực tiếp theo từng nhóm bệnh lý, toàn bộ kho dữ liệu trong thư mục project_cuoi_ki/data/ được trích xuất tự động từ bộ cơ sở dữ liệu gốc đầy đủ mitdb-1.0.0 (48 bản ghi chuẩn MIT-BIH Arrhythmia Database) thông qua kịch bản scripts/organize_and_extract_mitdb.py và phân chia thành 6 thư mục con chuyên biệt (Bảng 9). Với các đoạn AFIB, hàm find_afib_window tự động tìm cửa sổ 30 s nằm hoàn toàn trong cơn (AFIB được bác sĩ đánh dấu và ưu tiên đoạn ít nhịp PVC xen kẽ nhất; với các đoạn PVC/PAC, hàm find_ectopic_window chọn cửa sổ 30 s chứa số nhịp ngoại vị đặc trưng (PVC: 4–22 nhịp; PAC: 2–14 nhịp). Ngoài ra, scripts/generate_sample_data.py tạo 6 bản ghi mẫu tổng hợp dài 12 s bằng cách chồng chập các xung Gaussian mô phỏng sóng P–Q–R–S–T kèm nhiễu trôi nền (0,25 Hz + 0,12 Hz), nhiễu lưới 50 Hz (0,11 mV) và nhiễu cơ EMG trắng (σ = 0,035 mV).",
    )
    add_table_styled(
        doc,
        "Bảng 9. Tổ chức cấu trúc 6 thư mục con dữ liệu ECG theo phân nhóm bệnh lý trong project_cuoi_ki/data/",
        ["Tên thư mục con", "Tên hiển thị GUI", "Số bản ghi", "Nguồn gốc và nội dung các tệp dữ liệu bên trong"],
        [
            ["00_data_mau/", "0. Data mẫu & Nhiễu", "9 (+3 nhãn)", "6 bản ghi tổng hợp chuẩn hóa (NSR, Brady, Tachy, PVC, AFib, PAC @ 360 Hz, 12 s) + 3 bản ghi MIT-BIH Noise Stress Test (118e24, 118e12, 118e00 dài 120 s @ SNR 24, 12, 0 dB)"],
            ["01_nhip_binh_thuong_NSR/", "1. Bình thường (NSR)", "5 (+5 nhãn)", "mit_100_NSR, mit_103_NSR, mit_112_NSR, mit_115_NSR, mit_122_NSR (mỗi bản ghi 30 s = 10.800 mẫu)"],
            ["02_nhip_cham_nhanh_\nBRADY_TACHY/", "2. Chậm / Nhanh\n(BRADY/TACHY)", "5 (+5 nhãn)", "3 ca nhịp chậm (mit_117_BRADY 49,8 BPM; mit_123_BRADY 46,7 BPM; mit_231_BRADY 35,4 BPM) + 2 ca nhịp nhanh (mit_213_TACHY 110,4 BPM; mit_215_TACHY 110,9 BPM)"],
            ["03_ngoai_tam_thu_that_PVC/", "3. Ngoại tâm thu thất\n(PVC)", "5 (+5 nhãn)", "mit_106_PVC (đa ổ), mit_119_PVC (nhịp đôi/ba), mit_200_PVC, mit_208_PVC, mit_233_PVC (30 s kèm nhãn đỉnh R)"],
            ["04_rung_nhi_AFIB/", "4. Rung nhĩ (AFib)", "5 (+5 nhãn)", "mit_201_AFIB, mit_202_AFIB, mit_210_AFIB, mit_219_AFIB, mit_221_AFIB (trích trong cơn (AFIB)"],
            ["05_ngoai_tam_thu_nhi_PAC/", "5. Ngoại tâm thu nhĩ\n(PAC)", "5 (+4 nhãn)", "mit_118_PAC, mit_209_PAC, mit_220_PAC, mit_222_PAC (30 s @ 360 Hz) + A00027_AtrialPremature.mat (PhysioNet 2017 @ 300 Hz)"],
        ],
        col_widths_in=[1.70, 1.30, 0.80, 2.70],
        font_pt=10.0,
    )

    add_heading_2(doc, "3.2. Triển khai các mô-đun phần mềm PC và giao diện GUI")
    add_body(
        doc,
        "Mô-đun nạp dữ liệu đa năng (app/data_loader.py) được thiết kế để mở được hầu hết định dạng tệp ECG thực tế mà người dùng gặp phải (Bảng 10). Khi phát hiện tệp không chứa thông tin tần số lấy mẫu (fs_assumed = True), giao diện tự động hiển thị cảnh báo nhắc người dùng kiểm tra ô nhập f_s ở thanh bên trái. Ngoài ra, mỗi khi mở file mới, ô f_s luôn đặt lại về giá trị mặc định 360 Hz (không kế thừa nhầm f_s của file trước đó).",
    )
    add_table_styled(
        doc,
        "Bảng 10. Các định dạng tệp dữ liệu ECG được hỗ trợ bởi mô-đun app/data_loader.py",
        ["Định dạng tệp", "Cách nhận diện & Xử lý", "Xác định tần số lấy mẫu f_s", "Hỗ trợ nhãn chuẩn"],
        [
            ["CSV/TXT 1 cột", "Tự nhận dấu phân cách (, ; tab, space) & bỏ qua header chữ", "Mặc định 360 Hz (cảnh báo fs_assumed = True)", "Tự động nạp *_ann.csv"],
            ["CSV/TXT 2 cột", "Kiểm tra cột 1 tăng đơn điệu (CV(Δt) < 0,05)", "Tự ước lượng từ median(Δt) (giây hoặc ms)", "Tự động nạp *_ann.csv"],
            ["CSV nhiều cột", "Tìm cột chứa từ khóa ecg/mlii/signal/lead/val", "Ước lượng từ cột 'time' nếu có; nếu không 360 Hz", "Tự động nạp *_ann.csv"],
            ["Dataset theo hàng", "Số cột > 20 (ví dụ dạng ECG5000)", "Lấy nhịp đầu tiên (row 0, bỏ nhãn cuối) @ 125 Hz", "Không áp dụng"],
            ["MATLAB (.mat)", "Đọc mảng số đầu tiên qua scipy.io.loadmat", "Đọc khóa fs/Fs/sampling_rate; file A*.mat mặc định 300 Hz", "Tự động bỏ qua"],
        ],
        col_widths_in=[1.25, 2.05, 1.95, 1.25],
        font_pt=10.0,
        cell_pad_v=20,
    )
    add_bullet(
        doc,
        "Mô-đun cầu nối HIL & Mô phỏng chính xác từng mẫu (app/stm32_bridge.py): ",
        "cung cấp hai chế độ hoàn toàn tương thích: (1) run_stm32_uart_hil đóng gói luồng mẫu ECG2 gửi xuống cổng COM qua pyserial (115200 bps), cộng dồn exec_us trả về qua từng khung 512 mẫu; (2) simulate_stm32_float32_hil cài đặt lớp StreamDetector bằng Python mô phỏng chính xác từng phép toán float32 của ecg_detect.c để kiểm thử ngay cả khi không cắm phần cứng. Khi tín hiệu đầu vào có f_s ≠ 360 Hz (như A00027.mat @ 300 Hz), hàm _prepare dùng resample_poly theo phân số tối giản Fraction(360/f_s) để nội suy chính xác về 360 Hz trước khi lọc, sau đó ánh xạ ngược về thang thời gian gốc để tính RMSE và tỷ lệ khớp đỉnh R.",
    )
    add_bullet(
        doc,
        "Mô-đun giao diện đồ họa (app/gui.py – CustomTkinter + Matplotlib): ",
        "thanh bên trái gồm bộ chọn 2 cấp (Chọn nhóm bệnh lý → Chọn file trong nhóm), nút mở file tùy ý, ô nhập f_s, menu chọn tần số lưới Notch 50 Hz (VN) / 60 Hz (MIT/US), các hộp kiểm bật/tắt tức thời từng khâu lọc (High-pass 0,5 Hz, Notch, Low-pass 40 Hz, ẩn/hiện sóng nhiễu gốc và đánh dấu sóng P), hộp chọn cổng COM (hoặc Mô phỏng Float32) có nút làm mới và nút xuất ảnh PNG 300 DPI. Khu vực chính gồm 4 thẻ KPI đổi màu động (bổ sung hiển thị PR ≈ ... ms khi xác nhận có sóng P xoang), đồ thị kép (ECG miền thời gian đánh dấu đỉnh R, tam giác cam bất thường, hình thoi tím sóng P + Phổ FFT có vạch động 50/60 Hz) kèm thanh công cụ zoom/pan (NavigationToolbar2Tk) và khung diễn giải lâm sàng tự động co giãn dòng.",
    )

    add_heading_2(doc, "3.3. Quy trình xây dựng Firmware STM32CubeIDE và cấu hình phần cứng")
    add_body(
        doc,
        "Dự án STM32CubeIDE được lưu trữ tại stm32_cubeide/ecg_hil_f401re (tên thư mục kế thừa từ dự án Lab cũ nhưng tệp .ioc và linker script đã cấu hình chính xác cho chip STM32F411RET6 / board NUCLEO-F411RE). Để dự án gọn nhẹ, dễ biên dịch trên mọi máy tính và không phụ thuộc gói thư viện mở rộng ARM.CMSIS-DSP, hàm lọc Biquad Direct Form I được đóng gói trực tiếp bằng C thuần trong Core/Inc/ecg_biquad.h (giữ nguyên tên hàm arm_biquad_cascade_df1_f32 và kiểu dữ liệu arm_biquad_casd_df1_inst_f32 của CMSIS-DSP). Firmware được biên dịch ở chế độ Debug (-O0) với FPU phần cứng (-mfpu=fpv4-sp-d16 -mfloat-abi=hard).",
    )
    add_figure(doc, fig8_pinout, "Hình 10. Cấu hình chân ngoại vi (Pinout) STM32F411RETx LQFP64 trên STM32CubeMX (USART2 PA2/PA3, LED LD2 PA5, SWD PA13/PA14, nút B1 PC13).", width_inches=4.90)
    add_figure(doc, fig9_clock, "Hình 11. Cấu hình cây xung nhịp (Clock Configuration) trên STM32CubeMX: HSI 16 MHz → PLL (/16 × 336 / 4) đạt HCLK = SYSCLK = 84 MHz, APB1 = 42 MHz, APB2 = 84 MHz.", width_inches=4.90)
    add_body(
        doc,
        "Sau khi biên dịch (0 errors, 0 warnings) và nạp qua ST-LINK, kịch bản python scripts/test_stm32.py COM9 kiểm tra nhanh tầng vật lý bằng cách gửi một khung thử ECG2 gồm 16 mẫu float32 giá trị 0 kèm cờ flags = 0xC7 (bật cả 3 lọc + Reset + Flush) và xác nhận vi điều khiển phản hồi đủ 76/76 byte bắt đầu bằng chuỗi RES2.",
    )

    add_heading_2(doc, "3.4. Kiểm thử hồi quy tự động và xác minh thuật toán C vs. Python")
    add_body(
        doc,
        "Bộ kiểm thử hồi quy tests/test_all.py tự động hóa 8 kịch bản kiểm tra khắt khe. Bảng 11 tổng hợp kết quả thực thi thực tế khi chạy trên môi trường Windows (.venv Python 3.13 + gcc UCRT64 sau khi bật _O_BINARY cho stdin trong tests/harness.c) đạt 8/8 PASS, 0 lỗi, 0 bỏ qua; Hình 12 minh họa trực quan 3 kịch bản kiểm thử bền vững quan trọng nhất.",
    )
    add_table_styled(
        doc,
        "Bảng 11. Kết quả thực thi bộ kiểm thử hồi quy tự động python tests/test_all.py (8/8 PASS)",
        ["Tên hàm kiểm thử", "Kịch bản kiểm tra", "Kết quả", "Ghi chú kỹ thuật thực tế"],
        [
            ["test_synthetic_labels", "Kiểm tra phân loại trên 6 bản ghi mẫu 01–06 (NSR, BRADY, TACHY, PVC, AFIB, PAC)", "PASS", "Đúng tuyệt đối 6/6 nhãn bệnh lý"],
            ["test_spike_does_not_blind_detector", "Chèn xung vuông +5 mV rộng 20 mẫu (5000–5020) vào mit_100_NSR.csv", "PASS", "Bắt đủ 41/41 đỉnh R, giữ đúng nhãn NSR (Hình 12a)"],
            ["test_nan_sample", "Chèn giá trị khuyết NaN vào mẫu #1000 của 01_normal_NSR.csv", "PASS", "Tự nội suy phục hồi mượt, không vỡ IIR, nhãn NSR (Hình 12b)"],
            ["test_noise_is_rejected", "Đưa 5 chuỗi nhiễu trắng Gauss (3.600 mẫu/chuỗi) vào hệ thống", "PASS", "Cả 5/5 chuỗi đều bị tầng SQI chặn mã NOISY (Hình 12c)"],
            ["test_stm32_sim_matches_pc", "Đối chiếu mô phỏng float32 StreamDetector trên 4 bản ghi (01_NSR, mit_100, mit_106, mit_209)", "PASS", "Khớp đỉnh R đạt 100,0% trên cả 4/4 bản ghi"],
            ["test_c_equals_python", "Biên dịch ecg_detect.c (O(1) MWI) + harness.c (_O_BINARY) bằng gcc", "PASS", "Khớp 100%: 41/41, 34/34, 44/44 và 178/178 đỉnh"],
            ["test_p_wave_sinus_vs_svt", "Kiểm tra sóng P trên nhịp xoang (NSR/BRADY/TACHY) vs. SVT (130 BPM) & AFib", "PASS", "Phân biệt đúng nhịp xoang, SVT mất P và AFib"],
            ["test_notch_60hz_suppression", "Chèn nhiễu lưới sin 60 Hz (0,25 mV) vào 01_normal_NSR.csv với notch_hz=60", "PASS", "Suy giảm 82,1 dB tại 60 Hz, giữ nguyên nhãn NSR"],
        ],
        col_widths_in=[1.85, 2.20, 0.62, 1.83],
        font_pt=10.0,
        cell_pad_v=22,
    )
    add_figure(doc, fig10, "Hình 12. Minh họa trực quan 3 kịch bản kiểm thử bền vững: (a) Chống gai +5 mV; (b) Tự phục hồi NaN; (c) Tầng SQI chặn nhiễu trắng.", width_inches=4.78)

    # ==========================================================================
    # PHẦN 4: THỬ NGHIỆM, ĐÁNH GIÁ ĐỊNH LƯỢNG VÀ PHÂN TÍCH KẾT QUẢ
    # ==========================================================================
    add_heading_1(doc, "PHẦN 4: THỬ NGHIỆM, ĐÁNH GIÁ ĐỊNH LƯỢNG VÀ PHÂN TÍCH KẾT QUẢ", page_break_before=True)

    add_heading_2(doc, "4.1. Đánh giá trên 24 bản ghi MIT-BIH (5 nhóm bệnh) và Noise Stress Test")
    add_body(
        doc,
        "Hệ thống được đánh giá định lượng toàn diện trên toàn bộ 24 bản ghi lâm sàng trích xuất từ mitdb-1.0.0 trải đều trong 5 thư mục bệnh lý (mỗi bản ghi dài 30 s = 10.800 mẫu, tổng cộng 968 nhịp tim thực được bác sĩ tim mạch gán nhãn) cùng 3 bản ghi kiểm tra chịu nhiễu MIT-BIH Noise Stress Test (118e24, 118e12, 118e00 dài 120 s = 43.200 mẫu mỗi bản ghi). Dung sai khớp vị trí đỉnh R đặt ở mức chuẩn quốc tế ANSI/AAMI EC57 (±100 ms, tương ứng ±36 mẫu ở 360 Hz). Bảng 12 hợp nhất đầy đủ số liệu từ results/danh_gia_24_ban_ghi_mitbih.csv kèm các chỉ số phân loại (CV_RR, pNN50, r_P) chạy trực tiếp trên dữ liệu thật.",
    )

    # Compute live extra metrics (CV_RR, pNN50, r_P) for each of the 24 records
    extra_map = {}
    for sub in sorted(os.listdir(DATA_DIR)):
        if not sub.startswith(("01_", "02_", "03_", "04_", "05_")):
            continue
        fdir = os.path.join(DATA_DIR, sub)
        for fn in sorted(os.listdir(fdir)):
            if not fn.endswith(".csv") or fn.endswith("_ann.csv"):
                continue
            d = load_ecg_file(os.path.join(fdir, fn))
            r = run_full_analysis(d.signal, d.fs, FilterConfig(), d.annotations)
            cv = float(np.std(r.rr_intervals_s) / (np.mean(r.rr_intervals_s) + 1e-9) * 100.0)
            _, _, p_c = beat_features(r.filtered_signal, r.r_peaks, r.rr_intervals_s, d.fs)
            rp = float(np.nanmedian(p_c)) if np.isfinite(p_c).any() else 0.0
            extra_map[fn] = (f"{cv:.1f}%", f"{rp:.2f}")

    mit_rows = []
    csv24_path = os.path.join(RESULTS_DIR, "danh_gia_24_ban_ghi_mitbih.csv")
    with open(csv24_path, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["nhom"] == "TONG_HOP":
                mit_rows.append([
                    "Tổng hợp 24 MIT-BIH", "24/24 (100%)", "—", "—", "—", "—",
                    r["TP"], r["FP"], r["FN"], r["Se_%"], r["PPV_%"], r["F1_%"],
                ])
            else:
                cv_s, rp_s = extra_map.get(r["file"], ("—", "—"))
                ok_mark = "✓" if r["nhan_chuan"] == r["chan_doan_app"] else f"→{r['chan_doan_app']}"
                mit_rows.append([
                    r["file"].replace(".csv", ""), f"{r['nhan_chuan']} {ok_mark}",
                    r["bpm"], cv_s, r["rmssd_ms"], rp_s,
                    r["TP"], r["FP"], r["FN"], r["Se_%"], r["PPV_%"], r["F1_%"],
                ])
    mit_rows.extend([
        ["118e24 (SNR 24 dB)", "Noise Stress", "83,6", "8,8%", "97,3", "—", "167", "0", "0", "100,00", "100,00", "100,00"],
        ["118e12 (SNR 12 dB)", "Noise Stress", "85,1", "17,4%", "147,0", "—", "159", "11", "3", "98,15", "93,53", "95,78"],
        ["118e00 (SNR 0 dB)", "Noise Stress", "93,1", "35,6%", "323,6", "—", "112", "74", "50", "69,14", "60,22", "64,37"],
    ])
    add_table_styled(
        doc,
        "Bảng 12. Kết quả phát hiện đỉnh R, đặc trưng HRV/sóng P và chẩn đoán trên 24 bản ghi MIT-BIH và 3 bản ghi Noise Stress",
        ["Bản ghi", "Kết quả", "BPM", "CV", "RMSSD", "r_P", "TP", "FP", "FN", "Se%", "PPV%", "F1%"],
        mit_rows,
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER] + [WD_ALIGN_PARAGRAPH.CENTER] * 10,
        col_widths_in=[1.12, 0.72, 0.44, 0.46, 0.52, 0.38, 0.32, 0.28, 0.28, 0.64, 0.64, 0.64],
        font_pt=9.0,
        cell_pad_v=12,
        cell_pad_h=18,
    )
    add_body(doc, "Ghi chú Bảng 12: ký hiệu ✓ nghĩa là chẩn đoán của ứng dụng trùng khớp nhãn chuẩn; ba bản ghi 118e* thuộc bộ thử nhiễu MIT-BIH Noise Stress Test. Phân tích kết quả định lượng:")
    add_bullet(
        doc,
        "Độ chính xác định vị đỉnh R đạt chuẩn cao trên dữ liệu đa bệnh lý: ",
        "trên tổng số 968 nhịp tim thật của 24 bản ghi MIT-BIH thuộc đủ 5 nhóm bệnh, thuật toán bắt đúng TP = 964 nhịp, chỉ phát sinh FP = 1 dương giả và bỏ sót FN = 4 nhịp (22/24 bản ghi đạt tuyệt đối F1 = 100,00%), đưa hiệu năng tổng thể đạt Độ nhạy Se = 99,59%, Độ chính xác dương PPV = 99,90% và Điểm F1 = 99,74%. Bốn nhịp bỏ sót (1 nhịp ở mit_215_TACHY và 3 nhịp ở mit_210_AFIB) đều là các nhịp ngoại vị thất biên độ điện thế cực nhỏ trên chuyển đạo MLII.",
    )
    add_bullet(
        doc,
        "Khả năng kháng nhiễu theo mức SNR (Hình 13): ",
        "trên bộ MIT-BIH Noise Stress Test (bản ghi 118 cộng thêm nhiễu điện cực thực tế theo 3 mức SNR giảm dần), hiệu năng giữ nguyên tuyệt đối F1 = 100,00% ở SNR = 24 dB và duy trì F1 = 95,78% (Se = 98,15%, PPV = 93,53%) ở mức nhiễu mạnh SNR = 12 dB. Khi nhiễu tăng tới mức cực đoan SNR = 0 dB (công suất nhiễu ngang bằng công suất tín hiệu và chồng lấp trực tiếp vào băng thông QRS 5–15 Hz), F1 giảm xuống 64,37% do giới hạn vật lý của lọc tuyến tính đơn kênh.",
    )
    add_figure(doc, fig11, "Hình 13. So sánh dạng sóng trước/sau lọc kèm nhãn bác sĩ và biểu đồ cột hiệu năng Se, PPV, F1 theo mức nhiễu SNR (118e24, 118e12, 118e00).", width_inches=4.80)

    add_heading_2(doc, "4.2. Phân tích thực nghiệm 5 nhóm bệnh lý trên phần mềm & kiểm chứng .mat 300 Hz")
    add_body(
        doc,
        "Trên cả 6 bản ghi mẫu tổng hợp (00_data_mau/) lẫn 24 bản ghi bệnh nhân thực thuộc 5 thư mục bệnh lý, hệ thống đạt tỷ lệ khớp nhãn 100% (trong đó cả 5/5 bản ghi nhóm 02 đều xác nhận rõ nguồn gốc xoang: Nhịp chậm xoang / Nhịp nhanh xoang với PR ≈ 136–200 ms). Toàn bộ 34 ảnh chụp màn hình chạy trực tiếp trên phần cứng STM32F411RE (COM3) được lưu trữ tại thư mục results/user_screenshots/. Bộ Hình 14a–14f trình bày 6 ảnh đại diện đầy đủ cho 5 phân nhóm bệnh lý MIT-BIH (tất cả đạt F1 = 100% và khớp đỉnh R STM32 100%), tiếp theo là đối chiếu chuỗi khoảng RR (Hình 15).",
    )
    add_figure(doc, fig_gui_nsr, "Hình 14a. GUI STM32 COM3 — Nhóm 1 NSR (mit_100_NSR.csv: 82,0 BPM, PR ≈ 158 ms, F1 = 100%, 534,47 ms, khớp R 100%).", width_inches=4.70)
    add_figure(doc, fig_gui_brady, "Hình 14b. GUI STM32 COM3 — Nhóm 2a Nhịp chậm xoang (mit_117_BRADY.csv: 49,8 BPM, PR ≈ 153 ms, F1 = 100%, 515,59 ms, khớp R 100%).", width_inches=4.70)
    add_figure(doc, fig_gui_tachy, "Hình 14c. GUI STM32 COM3 — Nhóm 2b Nhịp nhanh xoang (mit_213_TACHY.csv: 110,4 BPM, PR ≈ 136 ms, F1 = 100%, 557,37 ms, khớp R 100%).", width_inches=4.70)
    add_figure(doc, fig_gui_pvc, "Hình 14d. GUI STM32 COM3 — Nhóm 3 Ngoại tâm thu thất (mit_106_PVC.csv: 76,8 BPM, RMSSD = 650,9 ms, F1 = 100%, 496,29 ms, khớp R 100%).", width_inches=4.70)
    add_figure(doc, fig_gui_afib, "Hình 14e. GUI STM32 COM3 — Nhóm 4 Rung nhĩ (mit_221_AFIB.csv: 75,2 BPM, r_P = 0,43, F1 = 100%, 497,84 ms, khớp R 100%).", width_inches=4.70)
    add_figure(doc, fig_gui_pac, "Hình 14f. GUI STM32 COM3 — Nhóm 5 Ngoại tâm thu nhĩ (mit_222_PAC.csv: 82,6 BPM, RMSSD = 420,7 ms, F1 = 100%, 508,72 ms, khớp R 100%).", width_inches=4.70)
    add_figure(doc, fig13, "Hình 15. Đối chiếu đồ thị biến thiên chuỗi khoảng RR (Tachogram) thực tế giữa 5 phân nhóm bệnh lý trên dữ liệu MIT-BIH.", width_inches=4.80)
    add_body(
        doc,
        "Hình 16 mở rộng phân tích trên cả 3 góc nhìn: (a) & (b) Trực quan hóa phân bố đặc trưng của toàn bộ 24 bản ghi MIT-BIH cho thấy rõ ranh giới tự nhiên của các bệnh lý — nhóm NSR và BRADY/TACHY tập trung gọn ở góc dưới bên trái (CV_RR ≤ 7,8%) với tương quan sóng P rất cao (r_P ≥ 0,92); nhóm AFIB tách biệt hoàn toàn vào vùng loạn nhịp mạnh + mất sóng P (CV_RR 17,8–40,3%, RMSSD 162–373 ms, r_P chỉ còn 0,25–0,54 < 0,60); nhóm PVC có CV_RR và RMSSD rất lớn (264–651 ms) do nhịp đến sớm kèm nghỉ bù; nhóm PAC có nhịp đến sớm nhưng đa số giữ được tương quan sóng P cao (r_P = 0,70–0,95); (c) Phổ FFT chuẩn hóa cho thấy năng lượng của nhịp AFIB và PVC lan mạnh hơn về dải tần thấp 4–10 Hz so với nhịp xoang NSR; (d) Kiểm chứng khả năng đọc tệp nhị phân MATLAB (.mat) tần số lấy mẫu khác chuẩn trên A00027_AtrialPremature.mat (PhysioNet Challenge 2017, 9.000 mẫu @ 300 Hz, 30 s). Một điểm rất đáng lưu ý về tính trung thực khoa học: dù tên tệp gốc có nhãn AtrialPremature, nhưng với cấu hình luật hiện tại, đoạn 30 s này có nhịp rất không đều (CV_RR = 18,9%, RMSSD = 173,4 ms, pNN50 = 79,1%) nên ứng dụng phân loại là AFIB (91,4 BPM, 45 đỉnh R), đồng thời khi nội suy đa pha về 360 Hz để gửi xuống STM32 COM3 vẫn chạy trong 489,85 ms và đạt khớp đỉnh R 100,0% (sai số RMSE theo thang ADC thô là 53,19).",
    )
    add_figure(doc, fig14, "Hình 16. Phân cụm đặc trưng trên 24 bản ghi MIT-BIH (a, b), phổ FFT chuẩn hóa (c) và kiểm chứng tệp A00027_AtrialPremature.mat @ 300 Hz (d).", width_inches=4.80)

    add_heading_2(doc, "4.3. Kết quả kiểm định mù trên 21 đoạn MIT-BIH độc lập chưa từng xem")
    add_body(
        doc,
        "Để đánh giá trung thực khả năng tổng quát hóa của cây quyết định khi gặp dữ liệu hoàn toàn mới không được chọn lọc đoạn đẹp, kịch bản scripts/evaluate_new_records.py cắt cố định tại đúng phút thứ 5, 15 và 25 (mỗi đoạn 30 s) trên 7 bệnh nhân độc lập (105, 114, 205, 209, 219, 222, 223). Kết quả thu được từ results/danh_gia_chua_xem.csv được trình bày ở Bảng 13 và trực quan hóa bằng ma trận nhầm lẫn ở Hình 17.",
    )
    add_table_styled(
        doc,
        "Bảng 13. Kết quả kiểm định mù tại các lát cắt thời gian cố định (phút 5, 15, 25) trên 7 bệnh nhân MIT-BIH độc lập",
        ["Mã bản ghi", "Phút thứ 5 (Chuẩn / App)", "Phút thứ 15 (Chuẩn / App)", "Phút thứ 25 (Chuẩn / App)", "Tỷ lệ khớp"],
        [
            ["Bệnh nhân 105", "PVC / PAC (Lệch)", "NSR / NSR (Đúng)", "NSR / NSR (Đúng)", "2 / 3"],
            ["Bệnh nhân 114", "PVC / PVC (Đúng)", "NSR / NSR (Đúng)", "NSR / PVC (Lệch)", "2 / 3"],
            ["Bệnh nhân 205", "PVC / PVC (Đúng)", "PVC / PVC (Đúng)", "NSR / NSR (Đúng)", "3 / 3"],
            ["Bệnh nhân 209", "PAC / TACHY (Lệch)", "PAC / NSR (Lệch)", "PAC / PAC (Đúng)", "1 / 3"],
            ["Bệnh nhân 219", "PAC / PAC (Đúng)", "PVC / AFIB (Lệch)", "AFIB / AFIB (Đúng)", "2 / 3"],
            ["Bệnh nhân 222", "NSR / NSR (Đúng)", "PAC / PAC (Đúng)", "NSR / PVC (Lệch)", "2 / 3"],
            ["Bệnh nhân 223", "PVC / PVC (Đúng)", "PAC / PAC (Đúng)", "PVC / PVC (Đúng)", "3 / 3"],
            ["Tổng hợp 21 đoạn", "Đúng 5 / 7 đoạn", "Đúng 5 / 7 đoạn", "Đúng 5 / 7 đoạn", "15 / 21 (71,4%)"],
        ],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.CENTER] * 4,
        col_widths_in=[1.25, 1.45, 1.45, 1.45, 0.90],
        font_pt=9.0,
    )
    add_figure(doc, fig15, "Hình 17. Ma trận nhầm lẫn và độ nhạy theo từng lớp bệnh trên 21 đoạn kiểm định mù độc lập (kèm đối chiếu phiên bản cũ).", width_inches=4.78)
    add_body(
        doc,
        "Phân tích nguyên nhân 6 ca lệch trên tập mù và đối chiếu tiến hóa phiên bản: (1) Ở bản ghi 209 phút 5, bệnh nhân lên cơn nhịp nhanh trên thất (SVTA) do hàng loạt nhịp PAC phát liên tiếp ở tần số > 115 BPM khiến khoảng RR trở nên đều ở tần số cao, nên hệ thống báo TACHY (phản ánh đúng nhịp nhanh nhưng không tách được sóng P lẫn vào sóng T trước đó); ở phút 15 chỉ có 1 nhịp PAC đến sớm rất nhẹ (sát ngưỡng 0,82) nên hệ thống xếp vào NSR; (2) Ở bản ghi 219 phút 15, bệnh nhân vốn có nền rung nhĩ đang chuyển pha loạn nhịp rất mạnh kèm 1 nhịp PVC nên thuật toán mới ưu tiên cảnh báo mức nguy hiểm cao hơn là AFIB (ở tệp kiem_tra_truoc_khi_sua.csv trước khi bổ sung luật AFIB+PVC đạt 16/21 = 76,2%, nhưng khi đối chiếu trên tập phát triển cũ danh_gia_ban_ghi_moi_BAN_CU.csv chỉ đạt 14/21 = 66,7% do hay báo nhầm AFIB/PVC — cho thấy sự đánh đổi kinh điển giữa độ nhạy và tính tổng quát hóa ở bộ phân loại dựa trên luật ngưỡng); (3) Ở 105 phút 5 và 114/222 phút 25, nhiễu cử động điện cực cục bộ trên chuyển đạo đơn làm méo độ rộng QRS của một nhịp đơn lẻ.",
    )

    add_heading_2(doc, "4.4. Kết quả thực nghiệm HIL trên phần cứng NUCLEO-F411RE (COM3 / COM9)")
    add_body(
        doc,
        "Kết nối trực tiếp board NUCLEO-F411RE với máy tính qua cổng ST-LINK Virtual COM Port (115200 bps, firmware Debug -O0, HCLK = 84 MHz; cổng COM3 ở đợt chụp 34 ảnh và COM9 ở đợt log CSV) và chạy đối chiếu HIL thu được kết quả đo chu kỳ phần cứng thực tế từ thanh ghi DWT->CYCCNT ở Bảng 14.",
    )
    add_table_styled(
        doc,
        "Bảng 14. Kết quả thực thi HIL thực tế trên chip STM32F411RET6 (84 MHz, ST-LINK VCP, Debug -O0)",
        ["Bản ghi thử nghiệm", "Số mẫu (Thời lượng)", "Nhãn PC", "Thời gian DSP (ms)", "Chu kỳ / mẫu", "Khớp R vs. PC", "RMSE lọc"],
        [
            ["01_normal_NSR.csv", "4.320 (12 s)", "NSR", "214,44 ms", "~4.169 (~49,6 µs)", "100,0%", "0,06622"],
            ["04_pvc_ventricular.csv", "4.320 (12 s)", "PVC", "211,62 ms", "~4.115 (~49,0 µs)", "92,9%", "0,09453"],
            ["mit_100_NSR.csv", "10.800 (30 s)", "NSR", "534,47 ms", "~4.157 (~49,5 µs)", "100,0%", "0,04633"],
            ["mit_117_BRADY.csv", "10.800 (30 s)", "BRADY", "515,59 ms", "~4.010 (~47,7 µs)", "100,0%", "0,10390"],
            ["mit_213_TACHY.csv", "10.800 (30 s)", "TACHY", "557,37 ms", "~4.335 (~51,6 µs)", "100,0%", "0,11060"],
            ["mit_106_PVC.csv", "10.800 (30 s)", "PVC", "496,29 ms", "~3.860 (~46,0 µs)", "100,0%", "0,16360"],
            ["mit_202_AFIB.csv", "10.800 (30 s)", "AFIB", "494,92 ms", "~3.849 (~45,8 µs)", "100,0%", "0,08677"],
            ["mit_221_AFIB.csv", "10.800 (30 s)", "AFIB", "497,84 ms", "~3.872 (~46,1 µs)", "100,0%", "0,05050"],
            ["mit_222_PAC.csv", "10.800 (30 s)", "PAC", "508,72 ms", "~3.957 (~47,1 µs)", "100,0%", "0,04870"],
            ["A00027.mat (@300→360Hz)", "10.800 (30 s)", "AFIB*", "489,85 ms", "~3.810 (~45,4 µs)", "100,0%", "53,19 (ADC)"],
            ["118e24.csv (24 dB)**", "43.200 (120 s)", "Noise", "1.997,52 ms", "~3.884 (~46,2 µs)", "100,0%", "0,14790"],
            ["118e12.csv (12 dB)**", "43.200 (120 s)", "Noise", "2.021,21 ms", "~3.930 (~46,8 µs)", "98,2%", "0,28980"],
            ["118e00.csv (0 dB)**", "43.200 (120 s)", "Noise", "1.970,98 ms", "~3.833 (~45,6 µs)", "96,2%", "1,01500"],
        ],
        col_aligns=[WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.CENTER] * 6,
        col_widths_in=[1.42, 0.92, 0.60, 0.88, 1.14, 0.72, 0.80],
        font_pt=9.2,
        cell_pad_v=12,
        cell_pad_h=22,
    )
    add_body(
        doc,
        "(*) Ghi chú: tại thời điểm chạy log ket_qua_stm32_f411re.csv, đoạn cắt mit_209_A.csv cũ được gán nhãn TACHY; sau khi tái trích xuất cửa sổ PAC chuẩn hơn ở organize_and_extract_mitdb.py, mit_209_PAC.csv được nhận diện là PAC. (**) Ba bản ghi 118e* dài 120 s đo trước khi đổi đệm phản xạ 3 s của lọc High-pass trên PC.",
        space_after_pt=4.0,
    )
    add_figure(doc, fig16, "Hình 18. Ảnh chụp GUI thực tế chạy trên STM32F411RE COM3 đối chiếu sóng lọc PC (xanh dương liền) và STM32 UART (xanh lá nét đứt) trên mit_202_AFIB.csv.", width_inches=4.80)
    add_figure(doc, fig17, "Hình 19. Biểu đồ hiệu năng tính toán trên STM32F411RE (84 MHz, -O0), tỷ trọng CPU vs. UART (1 khung 512 mẫu) và đối chiếu RMSE / khớp đỉnh R.", width_inches=4.80)
    add_body(doc, "Đánh giá kỹ thuật chuyên sâu từ kết quả phần cứng:")
    add_bullet(
        doc,
        "1. Khả năng đáp ứng thời gian thực (Real-time Margin) cực lớn: ",
        "trung bình trên cả 9 bản ghi (ngay cả khi biên dịch Debug -O0 chưa bật tối ưu -O2/-O3), STM32F411RE ở 84 MHz chỉ cần ~3.990 chu kỳ xung nhịp (≈ 47,5 µs/mẫu; ~48,1 µs trên 6 bản ghi chính) để hoàn tất trọn vẹn 4 tầng lọc Biquad float32 cộng với máy trạng thái Pan–Tompkins. So với chu kỳ lấy mẫu thực T_s = 2.777,8 µs (f_s = 360 Hz), tốc độ xử lý nhanh gấp ~58,5 lần yêu cầu thời gian thực, chỉ chiếm 1,71% tải CPU. Nếu bật tối ưu hóa biên dịch -O2/-O3 hoặc dùng trực tiếp ARM CMSIS-DSP SIMD, tải CPU còn có thể hạ xuống dưới 0,5%.",
    )
    add_bullet(
        doc,
        "2. Nút thắt băng thông truyền thông nối tiếp UART HIL: ",
        "trên Hình 19 (inset), để truyền một khung 512 mẫu (2.055 byte đi + 2.060 byte về ở 115200 bps, 10 bit/byte), thời gian truyền dây chiếm tới ~357 ms trong khi CPU chỉ mất ~24,6 ms tính toán (gấp hơn 14 lần thời gian DSP). Điều này khẳng định nút thắt tốc độ trong mô hình kiểm thử HIL là đường truyền ST-LINK VCP, không phải năng lực tính toán của vi điều khiển.",
    )
    add_bullet(
        doc,
        "3. Lý giải định lượng sự sai khác dạng sóng PC vs. STM32 (Hình 18): ",
        "đường nét đứt xanh lá (STM32 UART) bám sát đường xanh dương liền (PC), nhưng thể hiện ba hiện tượng vật lý hoàn toàn phù hợp với phân tích cực–không và độ trễ nhóm ở Hình 4: (a) Ngay sau sườn xuống dốc đứng của mỗi đỉnh R (vùng đoạn ST khoảng −0,3 đến −0,5 mV), đường STM32 võng âm sâu hơn một chút (undershoot) do đáp ứng pha phi tuyến của bộ lọc High-pass IIR nhân quả 0,5 Hz (rõ hơn ở các nhịp PVC rộng biên độ lớn của mit_106_PVC làm RMSE = 0,167, so với mit_100_NSR chỉ 0,046); (b) Đường STM32 dịch trễ sang phải một độ trễ nhóm nhỏ (~4 mẫu ≈ 11–12 ms ở vùng QRS); và (c) Trong 0,4 s đầu tiên, STM32 có quá độ khởi tạo ngắn do các thanh ghi trạng thái bắt đầu từ 0 trong khi PC có đệm phản xạ 3 s.",
    )
    add_bullet(
        doc,
        "4. Tính bất biến của khoảng RR đối với độ trễ pha bộ lọc: ",
        "do mọi phức bộ QRS có cùng hình thái đều chịu cùng một độ trễ nhóm τ_g như nhau khi đi qua chuỗi lọc nhân quả trên STM32, phép hiệu RRᵢ = t(Rᵢ₊₁) − t(Rᵢ) triệt tiêu hoàn toàn hằng số trễ này. Kết quả là vị trí các đỉnh R phát hiện trực tiếp trên chip STM32F411RE trùng khớp 100,0% với nhánh PC trên cả 4 bản ghi bệnh lý lâm sàng MIT-BIH và đạt 96,2%–100,0% trên 3 bản ghi Noise Stress Test.",
    )

    # ==========================================================================
    # PHẦN 5: KẾT LUẬN, HẠN CHẾ VÀ HƯỚNG PHÁT TRIỂN
    # ==========================================================================
    add_heading_1(doc, "PHẦN 5: KẾT LUẬN, HẠN CHẾ VÀ HƯỚNG PHÁT TRIỂN", page_break_before=True)

    add_heading_2(doc, "5.1. Tổng kết các kết quả đạt được")
    add_bullet(doc, "Hoàn thiện chuỗi thuật toán DSP xử lý tín hiệu điện tim độ chính xác cao: ", "kết hợp chuỗi lọc IIR Biquad 3 tầng (High-pass 0,5 Hz, Notch 50/60 Hz tùy chọn, Low-pass 40 Hz), phân tích phổ Real FFT cửa sổ Hanning, phát hiện đỉnh R Pan–Tompkins cải tiến và phát hiện sóng P bằng nhịp mẫu trung vị (phân biệt Nhịp nhanh/chậm xoang vs. nghi SVT). Trên 24 bản ghi lâm sàng MIT-BIH (968 nhịp tim thật), hệ thống đạt Se = 99,59%, PPV = 99,90% và F1 = 99,74%; bộ kiểm thử tự động đạt tuyệt đối 8/8 PASS (bao gồm đối chiếu C vs. Python khớp 100%).")
    add_bullet(doc, "Xây dựng kho dữ liệu chuẩn hóa và bộ phân loại 5 nhóm bệnh lý có tính giải thích: ", "tổ chức bài bản kho dữ liệu trích xuất từ mitdb-1.0.0 thành 5 thư mục bệnh lý cùng thư mục dữ liệu mẫu; thiết kế tầng kiểm định SQI (chặn 5/5 chuỗi nhiễu trắng thành NOISY) và cây quyết định kết hợp đặc trưng nhịp (BPM, CV_RR, RMSSD, pNN50) với hình thái (QRS width, r_QRS, r_P), đạt 24/24 (100%) trên bộ phân nhóm bệnh lý và 15/21 (71,4%) trên tập kiểm định mù cố định thời gian.")
    add_bullet(doc, "Xây dựng hoàn chỉnh phần mềm PC GUI và đồng xử lý nhúng NUCLEO-F411RE HIL: ", "ứng dụng CustomTkinter + Matplotlib hỗ trợ linh hoạt .csv, .txt, .mat, tùy chọn Notch 50/60 Hz và đánh dấu sóng P trực quan; firmware C thuần trên STM32F411RE được tối ưu tổng trượt MWI O(1) (tái đồng bộ mỗi 54 mẫu chống trôi float32), chỉ chiếm ~8,89 KB SRAM (~6,9% của 128 KB), xử lý nhanh gấp ~58,5 lần thời gian thực (1,71% tải CPU ở Debug -O0) và khớp 100,0% đỉnh R trên cả 4 bản ghi MIT-BIH đối chiếu qua cổng COM9.")

    add_heading_2(doc, "5.2. Hạn chế của đề tài")
    add_bullet(doc, "Giới hạn của phân tích đơn chuyển đạo dựa trên luật ngưỡng: ", "trên một chuyển đạo duy nhất, sóng P nhỏ trong các cơn nhịp nhanh nhĩ liên tục (SVTA) dễ bị lấp vào sóng T của nhịp trước khiến hệ thống chỉ dừng ở kết luận TACHY; ngoài ra một số ổ ngoại tâm thu thất có vectơ khử cực chiếu gần vuông góc trục chuyển đạo sẽ cho hình chiếu QRS hẹp dễ nhầm với PAC. Trường hợp A00027_AtrialPremature.mat cũng cho thấy luật ngưỡng cố định đôi khi nhạy với các cơn nhịp không đều mạnh.")
    add_bullet(doc, "Biến dạng pha đoạn ST trên nhánh lọc IIR nhân quả nhúng: ", "bộ lọc Biquad IIR một chiều tối ưu bộ nhớ và tốc độ cho bài toán đếm nhịp – phát hiện loạn nhịp, nhưng hiện tượng võng âm nhẹ sau QRS khiến nó chưa phù hợp để đo chính xác độ chênh lên/chênh xuống đoạn ST trong chẩn đoán nhồi máu cơ tim cấp.")
    add_bullet(doc, "Băng thông UART và Notch phần cứng cố định 50 Hz: ", "giao tiếp UART 115200 bps giới hạn tốc độ truyền HIL (~357 ms/khung 512 mẫu); nhánh PC đã hỗ trợ chuyển đổi Notch 50 Hz / 60 Hz (suy giảm 82,1 dB tại 60 Hz), nhưng hệ số Notch trong bộ nhớ Flash của STM32 hiện vẫn cố định ở 50 Hz (tối ưu cho lưới điện Việt Nam).")

    add_heading_2(doc, "5.3. Hướng phát triển tiếp theo")
    add_bullet(doc, "Mở rộng đầu đo tương tự thời gian thực (Analog Front-End): ", "ghép nối module khuếch đại điện sinh học AD8232 vào ngõ vào ADC1_IN0 (chân PA0) của NUCLEO-F411RE, kích hoạt lấy mẫu cứng bằng TIM2_TRGO + DMA vòng kép ở đúng f_s = 360 Hz để bổ sung chế độ đo trực tiếp trên cơ thể người bên cạnh chế độ HIL.")
    add_bullet(doc, "Bộ lọc FIR pha tuyến tính và nâng cấp tốc độ truyền: ", "tận dụng ~119 KB SRAM còn trống của STM32F411RE để triển khai bộ lọc FIR đối xứng (arm_fir_f32) bảo toàn nguyên vẹn hình thái đoạn ST; nâng baudrate USART2 lên 921600 bps (hoặc chuyển sang USB CDC Full-Speed) và bật cờ tối ưu biên dịch -O2.")
    add_bullet(doc, "Đưa mô hình TinyML (1D-CNN) xuống vi điều khiển: ", "huấn luyện mạng nơ-ron tích chập một chiều nhẹ phân loại nhịp theo chuẩn AAMI 5 lớp trên toàn bộ 48 bản ghi MIT-BIH, lượng tử hóa int8 bằng STM32Cube.AI (X-CUBE-AI) và nhúng trực tiếp vào STM32F411RE để nâng cao độ chính xác trên các ca phức hợp đa ổ và nhịp nhanh nhĩ liên tục (PAC/SVTA).")

    # ==========================================================================
    # TÀI LIỆU THAM KHẢO
    # ==========================================================================
    add_heading_1(doc, "TÀI LIỆU THAM KHẢO", page_break_before=False)
    refs = [
        "[1]  J. Pan and W. J. Tompkins, “A Real-Time QRS Detection Algorithm,” IEEE Transactions on Biomedical Engineering, vol. BME-32, no. 3, pp. 230–236, Mar. 1985.",
        "[2]  G. B. Moody and R. G. Mark, “The impact of the MIT-BIH Arrhythmia Database,” IEEE Engineering in Medicine and Biology Magazine, vol. 20, no. 3, pp. 45–50, May–June 2001.",
        "[3]  G. B. Moody, W. E. Muldrow, and R. G. Mark, “A noise stress test for arrhythmia detectors,” Computers in Cardiology, vol. 11, pp. 381–384, 1984.",
        "[4]  ANSI/AAMI EC57:2012, Testing and reporting performance results of cardiac rhythm and ST segment measurement algorithms, Association for the Advancement of Medical Instrumentation, 2012.",
        "[5]  G. D. Clifford et al., “AF Classification from a Short Single Lead ECG Recording: The PhysioNet/Computing in Cardiology Challenge 2017,” Computing in Cardiology, vol. 44, pp. 1–4, 2017.",
        "[6]  Task Force of the European Society of Cardiology and the North American Society of Pacing and Electrophysiology, “Heart rate variability: standards of measurement, physiological interpretation, and clinical use,” Circulation, vol. 93, no. 5, pp. 1043–1065, 1996.",
        "[7]  A. V. Oppenheim and R. W. Schafer, Discrete-Time Signal Processing, 3rd ed. Pearson, 2010.",
        "[8]  STMicroelectronics, RM0383 Reference Manual: STM32F411xC/E advanced Arm-based 32-bit MCUs, Rev. 3, 2018; và ARM Ltd., CMSIS-DSP Software Library Documentation (Biquad Cascade DF1).",
    ]
    for rf in refs:
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.32)
        p.paragraph_format.first_line_indent = Inches(-0.32)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.24
        append_rich_math_text(p, rf, font_pt=12.0)

    # ==========================================================================
    # PHỤ LỤC MÃ NGUỒN FIRMWARE NHÚNG (A, B, C)
    # ==========================================================================
    add_heading_1(doc, "PHỤ LỤC: MÃ NGUỒN FIRMWARE NHÚNG TRỌNG TÂM TRÊN STM32F411RE", page_break_before=True)
    add_body(
        doc,
        "Toàn bộ mã nguồn đầy đủ của phần mềm PC GUI, kịch bản trích xuất dữ liệu, bộ kiểm thử tự động và dự án STM32CubeIDE được lưu trữ trong thư mục project_cuoi_ki. Các phụ lục dưới đây trình bày những tệp mã nguồn C/Header cốt lõi chạy trực tiếp trên vi điều khiển NUCLEO-F411RE.",
    )

    with open(os.path.join(PROJECT_ROOT, "stm32_firmware", "main.c"), "r", encoding="utf-8") as f:
        stm_main = f.read()
    s_idx = stm_main.find("/* USER CODE BEGIN PD */")
    e_idx = stm_main.rfind("void SystemClock_Config(void)")
    main_snip = stm_main[s_idx:e_idx].strip() if (s_idx != -1 and e_idx > s_idx) else stm_main
    add_code_block(
        doc,
        "Phụ lục A — Khai báo bộ đệm, vòng lặp HIL ECG2/RES2, lọc Biquad và đo chu kỳ DWT (stm32_firmware/main.c):",
        main_snip,
        font_pt=6.7,
    )

    with open(os.path.join(PROJECT_ROOT, "stm32_firmware", "ecg_biquad.h"), "r", encoding="utf-8") as f:
        stm_biq = f.read()
    with open(os.path.join(PROJECT_ROOT, "stm32_firmware", "ecg_coeffs.h"), "r", encoding="utf-8") as f:
        stm_coef = f.read()
    add_code_block(
        doc,
        "Phụ lục B1 — Hàm lọc Biquad Direct Form I thuần C tương thích CMSIS-DSP (stm32_firmware/ecg_biquad.h):",
        stm_biq,
        font_pt=6.7,
    )
    add_code_block(
        doc,
        "Phụ lục B2 — Bảng hệ số lọc số chuẩn hóa ở f_s = 360 Hz tự sinh (stm32_firmware/ecg_coeffs.h):",
        stm_coef,
        font_pt=6.6,
    )

    with open(os.path.join(PROJECT_ROOT, "stm32_firmware", "ecg_detect.c"), "r", encoding="utf-8") as f:
        stm_det = f.read()
    add_code_block(
        doc,
        "Phụ lục C — Máy trạng thái phát hiện đỉnh R Pan–Tompkins xử lý luồng từng mẫu (stm32_firmware/ecg_detect.c):",
        stm_det,
        font_pt=6.6,
    )

    doc.save(OUT_DOCX_PROJECT)
    doc.save(OUT_DOCX_ROOT)
    print("Saved improved Word report successfully:")
    print(" -", OUT_DOCX_PROJECT)
    print(" -", OUT_DOCX_ROOT)


if __name__ == "__main__":
    build_report()
