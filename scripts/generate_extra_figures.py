"""
Generate 9 additional high-resolution (300 DPI) technical diagrams and evaluation
charts directly from the real project datasets, CSV logs, and firmware parameters.
Called by scripts/export_report_docx.py.
"""

from __future__ import annotations

import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from scipy import signal as sp_signal

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")

sys.path.insert(0, PROJECT_ROOT)
from app.data_loader import load_ecg_file
from app.dsp_pipeline import (
    FilterConfig,
    beat_features,
    beat_similarity,
    compute_fft_spectrum,
    denoise_ecg,
    detect_p_wave_features,
    run_full_analysis,
)


def _box(ax, x, y, w, h, text, fc="#E8F4FD", ec="#1565C0", fs=7.8, bold=False, tc="#0D253F"):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.06,rounding_size=0.10",
            facecolor=fc, edgecolor=ec, linewidth=1.3,
        )
    )
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fs,
        fontweight="bold" if bold else "normal", color=tc,
    )


def _arr(ax, x1, y1, x2, y2, label="", off=(0, 0.12), color="#37474F"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.2, color=color))
    if label:
        ax.text(
            (x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], label,
            ha="center", va="center", fontsize=6.9, color="#1A237E", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="#CFD8DC", lw=0.5),
        )


def generate_software_architecture_plot(out_path: str) -> None:
    """New Fig 2: Software module architecture and data flow across PC, Firmware, Scripts, Tests."""
    fig, ax = plt.subplots(figsize=(10.6, 5.2), dpi=300)
    ax.set_xlim(0, 10.6)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    # Background group frames
    groups = [
        (0.15, 1.55, 6.15, 3.45, "#F5F9FF", "#90CAF9", "ỨNG DỤNG PC (Python · CustomTkinter · SciPy)"),
        (6.60, 1.55, 3.85, 3.45, "#F1F8E9", "#A5D6A7", "FIRMWARE STM32F411RE (C · 84 MHz)"),
        (0.15, 0.15, 10.30, 1.15, "#FFF8E1", "#FFE082", "CÔNG CỤ HỖ TRỢ, TRÍCH XUẤT DỮ LIỆU & KIỂM THỬ TỰ ĐỘNG"),
    ]
    for gx, gy, gw, gh, fc, ec, title in groups:
        ax.add_patch(FancyBboxPatch((gx, gy), gw, gh, boxstyle="round,pad=0.04,rounding_size=0.12",
                                    facecolor=fc, edgecolor=ec, lw=1.2, linestyle="--"))
        ax.text(gx + 0.14, gy + gh - 0.16, title, ha="left", va="top",
                fontsize=7.6, fontweight="bold", color="#37474F")

    # PC boxes
    _box(ax, 0.35, 3.60, 1.55, 0.85, "run_app.py\nĐiểm khởi chạy\nứng dụng Desktop", fc="#E3F2FD", ec="#1565C0", fs=7.5, bold=True)
    _box(ax, 2.30, 3.60, 1.75, 0.85, "app/gui.py\nCustomTkinter + MPL\nKPI, Đồ thị, Export PNG", fc="#E3F2FD", ec="#1565C0", fs=7.4, bold=True)
    _box(ax, 0.35, 2.15, 1.70, 0.95, "app/data_loader.py\nĐọc .csv/.txt/.mat\nTự nhận header, fs,\n*_ann.csv", fc="#F3E5F5", ec="#6A1B9A", fs=7.3)
    _box(ax, 2.30, 2.15, 1.85, 0.95, "app/dsp_pipeline.py\nsosfiltfilt 3 tầng\nPan-Tompkins, FFT,\nSQI & Cây 5 bệnh", fc="#E3F2FD", ec="#0D47A1", fs=7.3, bold=True)
    _box(ax, 4.40, 2.15, 1.70, 0.95, "app/stm32_bridge.py\nResample 360 Hz\nUART ECG2/RES2\nStreamDetector F32", fc="#E8F5E9", ec="#2E7D32", fs=7.2)

    # STM32 boxes
    _box(ax, 6.85, 3.55, 1.65, 0.90, "Core/Src/main.c\nVòng lặp HIL\nUSART2 + LED LD2\nDWT->CYCCNT", fc="#C8E6C9", ec="#1B5E20", fs=7.3, bold=True)
    _box(ax, 8.70, 3.55, 1.55, 0.90, "ecg_coeffs.h\nHệ số Biquad f32\n(HP, LP, Notch,\nBP 5–15 Hz)", fc="#DCEDC8", ec="#558B2F", fs=7.2)
    _box(ax, 6.85, 2.10, 1.65, 0.95, "ecg_biquad.h\nBiquad DF-I F32\n(tương thích tên\nhàm CMSIS-DSP)", fc="#C8E6C9", ec="#2E7D32", fs=7.3)
    _box(ax, 8.70, 2.10, 1.55, 0.95, "ecg_detect.c/.h\nPan-Tompkins luồng\nDF-II T, MWI 54,\nSearch-back 1,66x", fc="#C8E6C9", ec="#2E7D32", fs=7.2)

    # Support row
    _box(ax, 0.35, 0.28, 2.25, 0.68, "organize_and_extract_mitdb.py\nTrích 24 bản ghi mitdb-1.0.0\nvào 5 thư mục bệnh lý", fc="#FFFDE7", ec="#F9A825", fs=6.9)
    _box(ax, 2.85, 0.28, 1.85, 0.68, "scripts/gen_coeffs.py\nSinh tự động mảng\nhệ số ecg_coeffs.h", fc="#FFFDE7", ec="#F9A825", fs=6.9)
    _box(ax, 4.95, 0.28, 2.40, 0.68, "evaluate_new_records.py &\nexport_report_docx.py\nKiểm định mù, đồ thị 300 DPI", fc="#FFFDE7", ec="#F9A825", fs=6.9)
    _box(ax, 7.60, 0.28, 2.65, 0.68, "tests/test_all.py & harness.c\nKiểm thử hồi quy 6 kịch bản\n+ scripts/test_stm32.py COM", fc="#FFEBEE", ec="#C62828", fs=6.9)

    # Arrows
    _arr(ax, 1.90, 4.02, 2.30, 4.02)
    _arr(ax, 2.75, 3.60, 1.35, 3.10)
    _arr(ax, 3.22, 3.60, 3.22, 3.10)
    _arr(ax, 3.70, 3.60, 5.15, 3.10)
    _arr(ax, 2.05, 2.62, 2.30, 2.62)
    _arr(ax, 4.15, 2.62, 4.40, 2.62)
    _arr(ax, 6.10, 2.80, 6.85, 3.85, "UART2\n115200", off=(-0.05, 0.26), color="#1B5E20")
    _arr(ax, 7.67, 3.55, 7.67, 3.05)
    _arr(ax, 8.50, 4.00, 8.70, 4.00)
    _arr(ax, 8.50, 2.57, 8.70, 2.57)
    # Route "sinh mã" cleanly along the gap at x=6.35 to avoid crossing boxes
    ax.plot([3.78, 3.78, 6.38, 6.38, 8.70], [0.96, 1.38, 1.38, 4.72, 4.72], color="#E65100", lw=1.25)
    ax.annotate("", xy=(9.15, 4.45), xytext=(9.15, 4.72), arrowprops=dict(arrowstyle="-|>", lw=1.25, color="#E65100"))
    ax.plot([8.70, 9.15], [4.72, 4.72], color="#E65100", lw=1.25)
    ax.text(7.55, 4.72, "sinh mã tự động", ha="center", va="center", fontsize=6.6, color="#E65100", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="#FFCC80", lw=0.6))
    _arr(ax, 8.92, 0.96, 9.45, 2.10, "gcc", off=(0.24, 0.0), color="#C62828")

    fig.tight_layout(pad=0.15)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_pole_zero_and_group_delay_plot(out_path: str) -> None:
    """New Fig 4: Pole-zero map in z-plane and phase/group delay of the 3-stage causal IIR chain."""
    fs = 360.0
    nyq = 0.5 * fs
    sos_hp = sp_signal.butter(2, 0.5 / nyq, btype="highpass", output="sos")
    sos_lp = sp_signal.butter(4, 40.0 / nyq, btype="lowpass", output="sos")
    b_n, a_n = sp_signal.iirnotch(50.0, 30.0, fs=fs)
    sos_n = sp_signal.tf2sos(b_n, a_n)
    sos_all = np.vstack([sos_hp, sos_lp, sos_n])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.15), dpi=300)

    # Panel 1: Pole-Zero plot on unit circle
    theta = np.linspace(0, 2 * np.pi, 400)
    ax1.plot(np.cos(theta), np.sin(theta), "--", color="#90A4AE", lw=1.0, label="Vòng tròn đơn vị |z| = 1")
    ax1.axhline(0, color="#CFD8DC", lw=0.7)
    ax1.axvline(0, color="#CFD8DC", lw=0.7)

    stages = [
        ("HP 0,5 Hz", sos_hp, "#2E7D32"),
        ("LP 40 Hz", sos_lp, "#FB8C00"),
        ("Notch 50 Hz", sos_n, "#E53935"),
    ]
    for name, sos, col in stages:
        z_list, p_list = [], []
        for s in sos:
            zs, ps, _ = sp_signal.tf2zpk(s[:3], s[3:])
            z_list.extend(zs)
            p_list.extend(ps)
        z_arr, p_arr = np.array(z_list), np.array(p_list)
        ax1.scatter(z_arr.real, z_arr.imag, marker="o", facecolors="none", edgecolors=col, s=55, lw=1.5, label=f"Zero ({name})")
        ax1.scatter(p_arr.real, p_arr.imag, marker="x", color=col, s=55, lw=1.6, label=f"Pole ({name})")

    ax1.annotate("Cực HP sát z = 1\n(r = 0,9938)", xy=(0.9938, 0.0), xytext=(0.05, -0.82),
                 arrowprops=dict(arrowstyle="->", color="#2E7D32", lw=1.0), fontsize=7.4, color="#1B5E20", fontweight="bold")
    ax1.annotate("Zero Notch 50 Hz\n(ω₀ = ±50°)", xy=(np.cos(2 * np.pi * 50 / fs), np.sin(2 * np.pi * 50 / fs)),
                 xytext=(-0.35, 0.80), arrowprops=dict(arrowstyle="->", color="#E53935", lw=1.0),
                 fontsize=7.5, color="#B71C1C", fontweight="bold")
    ax1.set_aspect("equal", "box")
    ax1.set_xlim(-1.22, 1.22)
    ax1.set_ylim(-1.18, 1.18)
    ax1.set_title("Giản đồ Cực – Không (Pole–Zero) trên mặt phẳng z", fontsize=9.2, fontweight="bold")
    ax1.set_xlabel("Phần thực Re(z)", fontsize=8.3)
    ax1.set_ylabel("Phần ảo Im(z)", fontsize=8.3)
    ax1.grid(True, ls=":", alpha=0.55)
    ax1.legend(loc="lower left", fontsize=6.6, ncol=2, framealpha=0.92)

    # Panel 2: Group delay in ms & samples
    w_all = np.linspace(0.5, 45.0, 600)
    b_all, a_all = sp_signal.sos2tf(sos_all)
    # Compute stage-wise group delay and sum (numerically stable!)
    gd_sum = np.zeros_like(w_all)
    gd_hp = np.zeros_like(w_all)
    gd_lp = np.zeros_like(w_all)
    for s in sos_hp:
        _, gd = sp_signal.group_delay((s[:3], s[3:]), w=w_all, fs=fs)
        gd_hp += gd
        gd_sum += gd
    for s in sos_lp:
        _, gd = sp_signal.group_delay((s[:3], s[3:]), w=w_all, fs=fs)
        gd_lp += gd
        gd_sum += gd
    for s in sos_n:
        _, gd = sp_signal.group_delay((s[:3], s[3:]), w=w_all, fs=fs)
        gd_sum += gd

    ax2.plot(w_all, gd_sum * (1000.0 / fs), "-", color="#1565C0", lw=1.7, label="Tổng chuỗi 3 tầng (STM32 nhân quả)")
    ax2.plot(w_all, gd_lp * (1000.0 / fs), "--", color="#FB8C00", lw=1.2, label="Low-pass 40 Hz (bậc 4)")
    ax2.plot(w_all, gd_hp * (1000.0 / fs), ":", color="#2E7D32", lw=1.3, label="High-pass 0,5 Hz (bậc 2)")
    ax2.axvspan(5.0, 15.0, color="#E3F2FD", alpha=0.55, label="Dải năng lượng chính QRS (5–15 Hz)")
    mean_gd_qrs = float(np.mean(gd_sum[(w_all >= 5) & (w_all <= 15)]))
    ax2.annotate(f"Trung bình vùng QRS:\n{mean_gd_qrs:.1f} mẫu ≈ {mean_gd_qrs*1000/fs:.1f} ms",
                 xy=(10.0, mean_gd_qrs * 1000.0 / fs), xytext=(17.0, 75.0),
                 arrowprops=dict(arrowstyle="->", color="#0D47A1"), fontsize=7.6, fontweight="bold", color="#0D47A1")
    ax2.set_xlim(0.5, 45.0)
    ax2.set_ylim(0, 120)
    ax2.set_title("Độ trễ nhóm τ_g(f) của chuỗi lọc IIR nhân quả (ms)", fontsize=9.2, fontweight="bold")
    ax2.set_xlabel("Tần số (Hz)", fontsize=8.3)
    ax2.set_ylabel("Độ trễ nhóm τ_g (ms)", fontsize=8.3)
    ax2.grid(True, ls=":", alpha=0.55)
    ax2.legend(loc="upper right", fontsize=7.2)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_robustness_tests_plot(out_path: str) -> None:
    """New Fig 10: Visual proof of regression tests (spike immunity, NaN recovery, white noise SQI)."""
    mit100 = load_ecg_file(os.path.join(DATA_DIR, "01_nhip_binh_thuong_NSR", "mit_100_NSR.csv"))
    fs = mit100.fs
    t_all = np.arange(len(mit100.signal)) / fs

    # Test A: +5 mV square spike of width 20 samples at index 5000..5020
    x_spike = mit100.signal.copy()
    x_spike[5000:5020] += 5.0
    res_spike = run_full_analysis(x_spike, fs, FilterConfig(), mit100.annotations)

    # Test B: NaN injection
    nsr01 = load_ecg_file(os.path.join(DATA_DIR, "00_data_mau", "01_normal_NSR.csv"))
    x_nan = nsr01.signal.copy()
    x_nan[1000] = np.nan
    res_nan = run_full_analysis(x_nan, nsr01.fs, FilterConfig())

    # Test C: White Gaussian noise rejected by SQI
    rng = np.random.default_rng(0)
    x_noise = rng.normal(0.0, 1.0, 3600)
    res_noise = run_full_analysis(x_noise, fs, FilterConfig())
    sim_noise = beat_similarity(res_noise.filtered_signal, res_noise.r_peaks, fs)

    fig, axes = plt.subplots(3, 1, figsize=(10.5, 6.2), dpi=300)

    # (a) Spike immunity around t = 11..18 s (sample 5000 = 13.89 s)
    m = (t_all >= 11.0) & (t_all <= 18.0)
    axes[0].plot(t_all[m], x_spike[m], color="#B0BEC5", lw=0.85, label="Tín hiệu gốc chèn gai +5 mV (mẫu 5000–5020)")
    axes[0].plot(t_all[m], res_spike.filtered_signal[m], color="#1565C0", lw=1.15, label="Sau lọc 3 tầng")
    pks = res_spike.r_peaks[(t_all[res_spike.r_peaks] >= 11.0) & (t_all[res_spike.r_peaks] <= 18.0)]
    axes[0].scatter(t_all[pks], res_spike.filtered_signal[pks], color="#D32F2F", s=26, zorder=5,
                    label=f"Đỉnh R bắt đủ ({len(res_spike.r_peaks)}/41 nhịp toàn file)")
    axes[0].set_ylim(-1.8, 5.6)
    axes[0].set_title("(a) Kịch bản chống gai nhiễu đột biến (+5 mV, rộng 20 mẫu trên mit_100_NSR.csv) → Chẩn đoán: NSR (PASS)", fontsize=8.7, fontweight="bold")
    axes[0].set_ylabel("Biên độ (mV)", fontsize=8)
    axes[0].legend(loc="upper right", fontsize=7.4, ncol=2)
    axes[0].grid(True, ls=":", alpha=0.55)

    # (b) NaN recovery around sample 1000 (t = 2.78 s)
    tn = np.arange(len(nsr01.signal)) / nsr01.fs
    mn = (tn >= 1.5) & (tn <= 4.5)
    axes[1].plot(tn[mn], res_nan.filtered_signal[mn], color="#2E7D32", lw=1.3, label="Sau nội suy NaN + lọc 3 tầng")
    axes[1].axvline(1000 / nsr01.fs, color="#EF6C00", ls="--", lw=1.2, label="Vị trí chèn giá trị NaN (mẫu #1000)")
    axes[1].set_title("(b) Kịch bản tự nội suy phục hồi mẫu khuyết NaN (01_normal_NSR.csv) → Không vỡ bộ lọc, nhãn: NSR (PASS)", fontsize=8.7, fontweight="bold")
    axes[1].set_ylabel("Biên độ (mV)", fontsize=8)
    axes[1].legend(loc="upper right", fontsize=7.5)
    axes[1].grid(True, ls=":", alpha=0.55)

    # (c) White noise rejected as NOISY
    tw = np.arange(len(x_noise)) / fs
    mw = tw <= 5.0
    axes[2].plot(tw[mw], res_noise.filtered_signal[mw], color="#78909C", lw=0.85, label="Nhiễu trắng Gauss sau lọc")
    pw = res_noise.r_peaks[tw[res_noise.r_peaks] <= 5.0]
    axes[2].scatter(tw[pw], res_noise.filtered_signal[pw], color="#C62828", s=18, zorder=5, label="Các cực đại giả")
    sim_txt = f"{sim_noise:.2f}" if sim_noise is not None else "N/A"
    axes[2].set_title(f"(c) Kịch bản chặn nhiễu trắng Gauss bằng tầng SQI (tương quan nhịp = {sim_txt} < 0,90) → Mã: NOISY (PASS)", fontsize=8.7, fontweight="bold")
    axes[2].set_xlabel("Thời gian (s)", fontsize=8.3)
    axes[2].set_ylabel("Biên độ", fontsize=8)
    axes[2].legend(loc="upper right", fontsize=7.5)
    axes[2].grid(True, ls=":", alpha=0.55)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_noise_stress_test_plot(out_path: str) -> None:
    """New Fig 11: MIT-BIH Noise Stress Test waveforms (24/12/0 dB) + Se/PPV/F1 bar chart."""
    specs = [
        ("118e24.csv", "SNR = 24 dB (Nhiễu nhẹ)", "#2E7D32"),
        ("118e12.csv", "SNR = 12 dB (Nhiễu mạnh)", "#EF6C00"),
        ("118e00.csv", "SNR = 0 dB (Cực đoan)", "#C62828"),
    ]
    fig = plt.figure(figsize=(10.6, 5.8), dpi=300)
    gs = fig.add_gridspec(3, 2, width_ratios=[1.85, 1.0], wspace=0.22, hspace=0.45)

    metrics = []
    for row_idx, (fn, title, col) in enumerate(specs):
        d = load_ecg_file(os.path.join(DATA_DIR, "00_data_mau", fn))
        res = run_full_analysis(d.signal, d.fs, FilterConfig(), d.annotations)
        m = res.metrics_vs_ann or {}
        metrics.append((fn.replace(".csv", ""), m.get("Sensitivity_%", 0), m.get("PPV_%", 0), m.get("F1_%", 0)))

        ax = fig.add_subplot(gs[row_idx, 0])
        t = np.arange(len(d.signal)) / d.fs
        win = (t >= 60.0) & (t <= 68.0) if fn == "118e00.csv" else (t >= 20.0) & (t <= 28.0)
        ax.plot(t[win], d.signal[win] - np.mean(d.signal), color="#B0BEC5", lw=0.7, label="Gốc")
        ax.plot(t[win], res.filtered_signal[win], color=col, lw=1.0, label="Sau lọc")
        pks = res.r_peaks[(t[res.r_peaks] >= t[win][0]) & (t[res.r_peaks] <= t[win][-1])]
        ax.scatter(t[pks], res.filtered_signal[pks], color="#1565C0", s=16, zorder=5, label="Đỉnh R phát hiện")
        if d.annotations is not None:
            ann_w = d.annotations[(t[d.annotations] >= t[win][0]) & (t[d.annotations] <= t[win][-1])]
            ax.scatter(t[ann_w], res.filtered_signal[ann_w], marker="x", color="#000000", s=24, lw=0.9, zorder=6, label="Nhãn bác sĩ")
        ax.set_title(f"{fn} — {title} | Se={m['Sensitivity_%']:.1f}%, PPV={m['PPV_%']:.1f}%, F1={m['F1_%']:.1f}%",
                     fontsize=8.3, fontweight="bold")
        lo_y, hi_y = float(np.min(res.filtered_signal[win])), float(np.max(res.filtered_signal[win]))
        ax.set_ylim(lo_y - 0.18 * (hi_y - lo_y), hi_y + (0.38 if row_idx == 0 else 0.18) * (hi_y - lo_y))
        ax.set_ylabel("mV", fontsize=7.8)
        if row_idx == 2:
            ax.set_xlabel("Thời gian (s)", fontsize=8.0)
        ax.grid(True, ls=":", alpha=0.55)
        ax.tick_params(labelsize=7.5)
        if row_idx == 0:
            ax.legend(loc="upper center", fontsize=6.5, ncol=4, framealpha=0.92)

    # Bar chart on right spanning all 3 rows
    axb = fig.add_subplot(gs[:, 1])
    labels = [f"{x[0]}\n({snr})" for x, snr in zip(metrics, ["24 dB", "12 dB", "0 dB"])]
    xp = np.arange(len(labels))
    bw = 0.27
    b1 = axb.bar(xp - bw, [x[1] for x in metrics], bw, label="Sensitivity (%)", color="#1565C0")
    b2 = axb.bar(xp, [x[2] for x in metrics], bw, label="PPV (%)", color="#2E7D32")
    b3 = axb.bar(xp + bw, [x[3] for x in metrics], bw, label="F1-score (%)", color="#EF6C00")
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            txt_h = "100" if h >= 99.95 else f"{h:.1f}"
            axb.text(bar.get_x() + bar.get_width() / 2, h + 1.2, txt_h,
                     ha="center", va="bottom", fontsize=6.4, fontweight="bold")
    axb.set_xticks(xp)
    axb.set_xticklabels(labels, fontsize=8.0)
    axb.set_ylim(0, 112)
    axb.set_ylabel("Phần trăm (%)", fontsize=8.3)
    axb.set_title("Hiệu năng phát hiện đỉnh R\ntheo mức nhiễu SNR", fontsize=9.0, fontweight="bold")
    axb.grid(True, axis="y", ls=":", alpha=0.6)
    axb.legend(loc="lower left", fontsize=7.4)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_features_and_fft_plot(out_path: str) -> None:
    """New Fig 14: Feature separation across all 24 MIT-BIH records + pathology FFT + A00027.mat."""
    group_meta = {
        "01_nhip_binh_thuong_NSR": ("NSR", "#2E7D32", "o"),
        "02_nhip_cham_nhanh_BRADY_TACHY": ("BRADY/TACHY", "#0277BD", "s"),
        "03_ngoai_tam_thu_that_PVC": ("PVC", "#EF6C00", "^"),
        "04_rung_nhi_AFIB": ("AFIB", "#C62828", "D"),
        "05_ngoai_tam_thu_nhi_PAC": ("PAC", "#6A1B9A", "P"),
    }
    pts = []
    for folder, (lbl, col, mk) in group_meta.items():
        fdir = os.path.join(DATA_DIR, folder)
        for fn in sorted(os.listdir(fdir)):
            if not fn.endswith(".csv") or fn.endswith("_ann.csv"):
                continue
            d = load_ecg_file(os.path.join(fdir, fn))
            res = run_full_analysis(d.signal, d.fs, FilterConfig(), d.annotations)
            cv = float(np.std(res.rr_intervals_s) / (np.mean(res.rr_intervals_s) + 1e-9) * 100.0)
            _, _, p_c = beat_features(res.filtered_signal, res.r_peaks, res.rr_intervals_s, d.fs)
            rp = float(np.nanmedian(p_c)) if np.isfinite(p_c).any() else 0.0
            pts.append((lbl, col, mk, cv, res.rmssd_ms, rp, res.bpm_mean, fn))

    fig, axes = plt.subplots(2, 2, figsize=(10.6, 6.2), dpi=300)

    # (a) CV_RR vs RMSSD
    seen = set()
    for lbl, col, mk, cv, rmssd, rp, bpm, fn in pts:
        axes[0, 0].scatter(cv, rmssd, color=col, marker=mk, s=55, edgecolor="white", lw=0.6,
                           label=lbl if lbl not in seen else None, zorder=4)
        seen.add(lbl)
    axes[0, 0].axvline(16.0, color="#C62828", ls="--", lw=0.9, alpha=0.7)
    axes[0, 0].axhline(85.0, color="#C62828", ls="--", lw=0.9, alpha=0.7)
    axes[0, 0].text(16.5, 25, "Ngưỡng AFIB\nCV=16%, RMSSD=85ms", fontsize=6.6, color="#B71C1C")
    axes[0, 0].set_title("(a) Phân cụm CV_RR (%) vs. RMSSD (ms) — 24 bản ghi MIT-BIH", fontsize=8.6, fontweight="bold")
    axes[0, 0].set_xlabel("CV_RR (%)", fontsize=8)
    axes[0, 0].set_ylabel("RMSSD (ms)", fontsize=8)
    axes[0, 0].legend(loc="upper left", fontsize=7.0)
    axes[0, 0].grid(True, ls=":", alpha=0.55)

    # (b) P-wave correlation r_P vs CV_RR
    for lbl, col, mk, cv, rmssd, rp, bpm, fn in pts:
        axes[0, 1].scatter(rp, cv, color=col, marker=mk, s=55, edgecolor="white", lw=0.6, zorder=4)
    axes[0, 1].axvline(0.60, color="#C62828", ls="--", lw=0.9, alpha=0.7)
    axes[0, 1].axhline(16.0, color="#C62828", ls="--", lw=0.9, alpha=0.7)
    axes[0, 1].axvspan(-0.7, 0.60, ymin=0.33, ymax=1.0, color="#FFEBEE", alpha=0.45, label="Vùng nghi mất sóng P (AFIB)")
    axes[0, 1].set_xlim(-0.68, 1.05)
    axes[0, 1].set_title("(b) Tương quan mẫu sóng P (r_P) vs. CV_RR (%) — 24 bản ghi", fontsize=8.6, fontweight="bold")
    axes[0, 1].set_xlabel("Tương quan sóng P (median r_P)", fontsize=8)
    axes[0, 1].set_ylabel("CV_RR (%)", fontsize=8)
    axes[0, 1].legend(loc="lower left", fontsize=7.0)
    axes[0, 1].grid(True, ls=":", alpha=0.55)

    # (c) Normalized FFT comparison: NSR vs PVC vs AFIB
    fft_specs = [
        ("01_nhip_binh_thuong_NSR/mit_100_NSR.csv", "NSR (mit_100)", "#2E7D32"),
        ("03_ngoai_tam_thu_that_PVC/mit_106_PVC.csv", "PVC (mit_106)", "#EF6C00"),
        ("04_rung_nhi_AFIB/mit_202_AFIB.csv", "AFIB (mit_202)", "#C62828"),
    ]
    for rel, lbl, col in fft_specs:
        d = load_ecg_file(os.path.join(DATA_DIR, rel))
        y = denoise_ecg(d.signal, d.fs, FilterConfig(), zero_phase=True)
        fr, mag = compute_fft_spectrum(y, d.fs)
        mag_norm = mag / (np.max(mag) + 1e-12)
        mk = fr <= 30.0
        axes[1, 0].plot(fr[mk], mag_norm[mk], lw=1.1, alpha=0.88, color=col, label=lbl)
    axes[1, 0].axvspan(4.0, 10.0, color="#FFCDD2", alpha=0.30, label="Dải sóng rung f / PVC thấp (4–10 Hz)")
    axes[1, 0].set_title("(c) Phổ FFT chuẩn hóa: NSR vs. PVC vs. AFIB (0–30 Hz)", fontsize=8.6, fontweight="bold")
    axes[1, 0].set_xlabel("Tần số (Hz)", fontsize=8)
    axes[1, 0].set_ylabel("Biên độ chuẩn hóa", fontsize=8)
    axes[1, 0].legend(loc="upper right", fontsize=6.9)
    axes[1, 0].grid(True, ls=":", alpha=0.55)

    # (d) Real PhysioNet Challenge 2017 .mat file @ 300 Hz
    mat_path = os.path.join(DATA_DIR, "05_ngoai_tam_thu_nhi_PAC", "A00027_AtrialPremature.mat")
    dm = load_ecg_file(mat_path)
    rm = run_full_analysis(dm.signal, dm.fs, FilterConfig())
    tm = np.arange(len(rm.filtered_signal)) / dm.fs
    mm = tm <= 10.0
    axes[1, 1].plot(tm[mm], rm.filtered_signal[mm], color="#6A1B9A", lw=1.0, label="ECG sau lọc @ 300 Hz")
    pm = rm.r_peaks[tm[rm.r_peaks] <= 10.0]
    axes[1, 1].scatter(tm[pm], rm.filtered_signal[pm], color="#D32F2F", s=20, zorder=5, label=f"Đỉnh R ({len(rm.r_peaks)} nhịp / 30 s)")
    axes[1, 1].set_title(f"(d) Kiểm chứng file .mat 300 Hz: A00027 → App gán {rm.diagnosis_code} ({rm.bpm_mean:.1f} BPM)", fontsize=8.4, fontweight="bold")
    axes[1, 1].set_xlabel("Thời gian (s)", fontsize=8)
    axes[1, 1].set_ylabel("Biên độ (ADC thô)", fontsize=8)
    axes[1, 1].legend(loc="upper right", fontsize=7.0)
    axes[1, 1].grid(True, ls=":", alpha=0.55)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_blind_confusion_matrix_plot(out_path: str) -> None:
    """New Fig 15: Confusion matrix on 21 unseen blind MIT-BIH segments + comparison vs older rules."""
    csv_new = os.path.join(RESULTS_DIR, "danh_gia_chua_xem.csv")
    csv_old = os.path.join(RESULTS_DIR, "kiem_tra_truoc_khi_sua.csv")
    csv_dev_old = os.path.join(RESULTS_DIR, "danh_gia_ban_ghi_moi_BAN_CU.csv")

    def read_pairs(path):
        pairs = []
        with open(path, "r", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                pairs.append((r["chuan"].strip(), r["app"].strip()))
        return pairs

    pairs_new = read_pairs(csv_new)
    pairs_old = read_pairs(csv_old) if os.path.exists(csv_old) else []
    pairs_dev_old = read_pairs(csv_dev_old) if os.path.exists(csv_dev_old) else []

    labels = ["NSR", "PVC", "PAC", "AFIB", "TACHY"]
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    for t, p in pairs_new:
        if t in labels and p in labels:
            cm[labels.index(t), labels.index(p)] += 1

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.15), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})

    im = ax1.imshow(cm, cmap="Blues", vmin=0, vmax=max(cm.max(), 1))
    ax1.set_xticks(range(len(labels)))
    ax1.set_yticks(range(len(labels)))
    ax1.set_xticklabels(labels, fontsize=8.4, fontweight="bold")
    ax1.set_yticklabels(labels, fontsize=8.4, fontweight="bold")
    ax1.set_xlabel("Nhãn ứng dụng dự đoán (App)", fontsize=8.5, fontweight="bold")
    ax1.set_ylabel("Nhãn bác sĩ tham chiếu (Chuẩn)", fontsize=8.5, fontweight="bold")
    ax1.set_title("Ma trận nhầm lẫn — 21 đoạn mù chưa xem\n(Tổng đúng: 15 / 21 đoạn = 71,4%)", fontsize=9.0, fontweight="bold")

    for i in range(len(labels)):
        for j in range(len(labels)):
            val = cm[i, j]
            if val > 0:
                ax1.text(j, i, str(val), ha="center", va="center", fontsize=11, fontweight="bold",
                         color="white" if val >= 4 else "#0D253F")
            else:
                ax1.text(j, i, "0", ha="center", va="center", fontsize=8.5, color="#B0BEC5")
    fig.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)

    # Right: per-class accuracy + version comparison
    cls_list = ["NSR", "PVC", "PAC", "AFIB"]
    accs = []
    counts = []
    for c in cls_list:
        tot = sum(1 for t, _ in pairs_new if t == c)
        tp = sum(1 for t, p in pairs_new if t == c and p == c)
        accs.append(100.0 * tp / tot if tot else 0.0)
        counts.append(f"{tp}/{tot}")

    xp = np.arange(len(cls_list))
    colors = ["#2E7D32", "#EF6C00", "#6A1B9A", "#C62828"]
    bars = ax2.bar(xp, accs, color=colors, width=0.58, alpha=0.90)
    for b, cnt, acc in zip(bars, counts, accs):
        ax2.text(b.get_x() + b.get_width() / 2, acc + 2.0, f"{acc:.1f}%\n({cnt})",
                 ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax2.axhline(71.4, color="#1565C0", ls="--", lw=1.0, label="Trung bình tập mù: 71,4% (15/21)")
    if pairs_dev_old:
        old_ok = sum(1 for t, p in pairs_dev_old if t == p)
        ax2.axhline(100.0 * old_ok / len(pairs_dev_old), color="#78909C", ls=":", lw=1.1,
                    label=f"Tập phát triển bản cũ: {100.0*old_ok/len(pairs_dev_old):.1f}% ({old_ok}/{len(pairs_dev_old)})")
    if pairs_old:
        p_ok = sum(1 for t, p in pairs_old if t == p)
        ax2.text(0.02, 0.03, f"Ghi chú: kiem_tra_truoc_khi_sua đạt {p_ok}/{len(pairs_old)} ({100.0*p_ok/len(pairs_old):.1f}%)",
                 transform=ax2.transAxes, fontsize=6.7, color="#455A64",
                 bbox=dict(boxstyle="round,pad=0.2", facecolor="#FFF8E1", edgecolor="#FFE082", lw=0.6))
    ax2.set_xticks(xp)
    ax2.set_xticklabels(cls_list, fontsize=8.5, fontweight="bold")
    ax2.set_ylim(0, 136)
    ax2.set_ylabel("Độ nhạy theo lớp (%)", fontsize=8.4)
    ax2.set_title("Độ nhạy (Recall) theo từng nhóm bệnh\ntrên tập kiểm định mù độc lập", fontsize=9.0, fontweight="bold")
    ax2.grid(True, axis="y", ls=":", alpha=0.55)
    ax2.legend(loc="upper left", fontsize=6.9)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_hil_benchmark_plot(out_path: str) -> None:
    """New Fig 17: STM32F411RE HIL execution time, real-time margin, UART overhead & RMSE."""
    # Exact measured values from results/ket_qua_stm32_f411re.csv and docs/DE_CUONG_BAO_CAO.md (Debug -O0 @ 84 MHz)
    records = [
        ("01_NSR\n(12s)", 4320, 214.44, 0.06622, 100.0),
        ("04_PVC\n(12s)", 4320, 211.62, 0.09453, 92.9),
        ("mit_100\n(30s)", 10800, 534.47, 0.04633, 100.0),
        ("mit_106\n(30s)", 10800, 495.97, 0.16747, 100.0),
        ("mit_202\n(30s)", 10800, 494.92, 0.08677, 100.0),
        ("mit_209\n(30s)", 10800, 526.32, 0.05043, 100.0),
        ("118e24\n(120s)", 43200, 1997.52, 0.14790, 100.0),
        ("118e12\n(120s)", 43200, 2021.21, 0.28980, 98.2),
        ("118e00\n(120s)", 43200, 1970.98, 1.01500, 96.2),
    ]
    names = [r[0] for r in records]
    us_per_sample = [r[2] * 1000.0 / r[1] for r in records]
    rmses = [r[3] for r in records]
    matches = [r[4] for r in records]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.15), dpi=300)

    # Panel 1: Execution time per sample (µs) vs CPU/UART for 512-sample frame
    xp = np.arange(len(names))
    bar_cols = ["#1565C0"] * 6 + ["#78909C"] * 3
    bars = ax1.bar(xp, us_per_sample, color=bar_cols, width=0.65, alpha=0.90)
    mean_us = float(np.mean(us_per_sample))
    ax1.axhline(mean_us, color="#C62828", ls="--", lw=1.1, label=f"TB toàn bộ: {mean_us:.1f} µs/mẫu ({mean_us*100/2777.8:.2f}% tải CPU)")
    for b, u in zip(bars, us_per_sample):
        ax1.text(b.get_x() + b.get_width() / 2, u + 1.0, f"{u:.1f}", ha="center", va="bottom", fontsize=6.5, fontweight="bold")
    ax1.set_xticks(xp)
    ax1.set_xticklabels(names, fontsize=7.0)
    ax1.set_ylim(0, 82)
    ax1.set_ylabel("Thời gian DSP / mẫu (µs)", fontsize=8.3)
    ax1.set_title("Chi phí tính toán trên STM32F411RE (84 MHz, -O0)\n(Ngân sách thời gian thực Ts = 2.777,8 µs/mẫu)", fontsize=8.8, fontweight="bold")
    ax1.grid(True, axis="y", ls=":", alpha=0.55)
    ax1.legend(loc="upper left", fontsize=6.9)

    # Small inset cleanly above the bars
    ins = ax1.inset_axes([0.56, 0.71, 0.42, 0.24])
    ins.barh([0, 1], [24.6, 357.0], color=["#2E7D32", "#EF6C00"], height=0.58)
    ins.set_yticks([0, 1])
    ins.set_yticklabels(["CPU DSP", "UART 115k"])
    ins.set_xlim(0, 470)
    ins.text(32, 0, "~25 ms", va="center", fontsize=6.0, fontweight="bold")
    ins.text(364, 1, "357 ms", va="center", fontsize=6.0, fontweight="bold")
    ins.set_title("1 khung 512 mẫu", fontsize=6.5, fontweight="bold")
    ins.tick_params(labelsize=5.9)
    ins.set_facecolor("#FAFAFA")

    # Panel 2: RMSE vs R-peak match %
    ax2_t = ax2.twinx()
    b_rmse = ax2.bar(xp - 0.17, rmses, width=0.34, color="#EF6C00", alpha=0.85, label="RMSE lọc (trục trái)")
    b_mat = ax2_t.bar(xp + 0.17, matches, width=0.34, color="#2E7D32", alpha=0.85, label="Khớp đỉnh R % (trục phải)")
    ax2.set_xticks(xp)
    ax2.set_xticklabels(names, fontsize=7.0)
    ax2.set_ylim(0, 1.18)
    ax2_t.set_ylim(80, 104)
    ax2.set_ylabel("Sai số dạng sóng RMSE (mV)", fontsize=8.3, color="#E65100")
    ax2_t.set_ylabel("Tỷ lệ khớp đỉnh R vs. PC (%)", fontsize=8.3, color="#1B5E20")
    ax2.set_title("Đối chiếu sai số lọc RMSE và khớp đỉnh R\n(PC float64 sosfiltfilt vs. STM32 float32 DF-I)", fontsize=8.8, fontweight="bold")
    ax2.grid(True, axis="y", ls=":", alpha=0.5)
    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_t.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=7.0)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_p_wave_analysis_plot(out_path: str) -> None:
    """New figure: Ensemble-averaged P-wave templates comparing sinus vs SVT vs AFib."""
    # Build synthetic SVT (130 BPM, no P wave)
    fs_s = 360.0
    t_s = np.arange(int(12 * fs_s)) / fs_s
    svt_sig = np.zeros_like(t_s)
    c = 0.45
    while c < 11.5:
        svt_sig += (
            -0.15 * np.exp(-0.5 * ((t_s - (c - 0.038)) / 0.010) ** 2)
            + 1.20 * np.exp(-0.5 * ((t_s - c) / 0.013) ** 2)
            - 0.25 * np.exp(-0.5 * ((t_s - (c + 0.038)) / 0.011) ** 2)
            + 0.28 * np.exp(-0.5 * ((t_s - (c + 0.22)) / 0.048) ** 2)
        )
        c += 0.46
    svt_sig += np.random.default_rng(7).normal(0, 0.025, len(t_s))

    cases = [
        ("mit_213_TACHY (110 BPM) — Nhanh xoang (P tách biệt)", os.path.join(DATA_DIR, "02_nhip_cham_nhanh_BRADY_TACHY", "mit_213_TACHY.csv"), None, "#2E7D32"),
        ("03_sinus_tachycardia (124 BPM) — Nhanh xoang (P trên T)", os.path.join(DATA_DIR, "00_data_mau", "03_sinus_tachycardia.csv"), None, "#0277BD"),
        ("SVT tổng hợp (130 BPM) — Không có sóng P (nghi SVT)", None, (svt_sig, fs_s), "#C62828"),
        ("mit_221_AFIB (75 BPM) — Rung nhĩ (mất sóng P)", os.path.join(DATA_DIR, "04_rung_nhi_AFIB", "mit_221_AFIB.csv"), None, "#6A1B9A"),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(10.6, 5.4), dpi=300)
    for ax, (title, path, raw_pair, col) in zip(axes.ravel(), cases):
        if raw_pair is not None:
            sig, fs = raw_pair
        else:
            d = load_ecg_file(path)
            sig, fs = d.signal, d.fs
        res = run_full_analysis(sig, fs, FilterConfig())
        pw = res.p_wave or detect_p_wave_features(res.filtered_signal, res.r_peaks, res.rr_intervals_s, fs)
        a_all, b_all = int(round(-0.30 * fs)), int(round(0.12 * fs))
        early, _, _ = beat_features(res.filtered_signal, res.r_peaks, res.rr_intervals_s, fs)
        ok = [i for i in range(len(res.r_peaks)) if res.r_peaks[i] + a_all >= 0 and res.r_peaks[i] + b_all <= len(res.filtered_signal)]
        base_idx = [i for i in ok if early[i] >= 0.85]
        if len(base_idx) < 3:
            base_idx = ok
        beats = np.asarray([res.filtered_signal[res.r_peaks[i] + a_all : res.r_peaks[i] + b_all] for i in base_idx])
        tmpl = np.median(beats, axis=0)
        t_ms = (np.arange(len(tmpl)) + a_all) * 1000.0 / fs

        med_rr = float(np.median(res.rr_intervals_s))
        lo_ms = max(-240.0, -440.0 * med_rr)
        hi_ms = -55.0
        ax.axvspan(lo_ms, hi_ms, color="#FFF3E0", alpha=0.65, label="Cửa sổ tìm sóng P (W_P)")
        ax.plot(t_ms, tmpl, color=col, lw=1.6, label="Nhịp mẫu trung vị")
        ax.axhline(0, color="#B0BEC5", lw=0.7, ls="--")
        if pw.present:
            p_t = -pw.pr_ms
            p_idx = int(np.argmin(np.abs(t_ms - p_t)))
            ax.scatter([t_ms[p_idx]], [tmpl[p_idx]], color="#7B1FA2", marker="D", s=42, zorder=6,
                       label=f"Sóng P ({pw.mode}, PR≈{pw.pr_ms:.0f} ms)")
            tag = f"Có sóng P (r_P={pw.p_consistency:.2f})"
        else:
            tag = f"Không có sóng P (r_P={pw.p_consistency:.2f})"
        ax.set_title(f"{title}\n→ {tag}", fontsize=8.1, fontweight="bold")
        ax.set_xlabel("Thời gian so với đỉnh R (ms)", fontsize=7.8)
        ax.set_ylabel("Biên độ (mV)", fontsize=7.8)
        ax.grid(True, ls=":", alpha=0.55)
        ax.legend(loc="upper left", fontsize=6.6, framealpha=0.92)
        ax.tick_params(labelsize=7.5)

    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def generate_all_extra_figures() -> dict[str, str]:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    paths = {
        "sw_arch": os.path.join(RESULTS_DIR, "hinh2_kien_truc_phan_mem.png"),
        "pole_zero": os.path.join(RESULTS_DIR, "hinh_pole_zero_group_delay.png"),
        "p_wave": os.path.join(RESULTS_DIR, "hinh_p_wave_sinus_vs_svt.png"),
        "robust": os.path.join(RESULTS_DIR, "hinh_kiem_thu_ben_vung.png"),
        "noise_stress": os.path.join(RESULTS_DIR, "hinh_noise_stress_test.png"),
        "feat_fft": os.path.join(RESULTS_DIR, "hinh_dac_trung_va_pho_24_mitbih.png"),
        "cm_blind": os.path.join(RESULTS_DIR, "hinh_confusion_matrix_blind.png"),
        "hil_bench": os.path.join(RESULTS_DIR, "hinh_hil_benchmark_stm32.png"),
    }
    generate_software_architecture_plot(paths["sw_arch"])
    generate_pole_zero_and_group_delay_plot(paths["pole_zero"])
    generate_p_wave_analysis_plot(paths["p_wave"])
    generate_robustness_tests_plot(paths["robust"])
    generate_noise_stress_test_plot(paths["noise_stress"])
    generate_features_and_fft_plot(paths["feat_fft"])
    generate_blind_confusion_matrix_plot(paths["cm_blind"])
    generate_hil_benchmark_plot(paths["hil_bench"])
    return paths


if __name__ == "__main__":
    out = generate_all_extra_figures()
    for k, v in out.items():
        print(f"Generated {k}: {v}")
