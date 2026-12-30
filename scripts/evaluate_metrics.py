

from __future__ import annotations

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from app.data_loader import load_ecg_file
from app.dsp_pipeline import FilterConfig, run_full_analysis
from app.stm32_bridge import simulate_stm32_float32_hil

DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")


def main() -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    cfg = FilterConfig()

    print("=== 1. DANH GIA PHAT HIEN DINH R (moi file co nhan *_ann.csv trong data/) ===")
    rows = ["file,TP,FP,FN,Se_%,PPV_%,F1_%"]
    total = {"TP": 0, "FP": 0, "FN": 0}
    for ann_name in sorted(f for f in os.listdir(DATA_DIR) if f.endswith("_ann.csv")):
        rec = ann_name[: -len("_ann.csv")] + ".csv"
        path = os.path.join(DATA_DIR, rec)
        if not os.path.exists(path):
            continue
        data = load_ecg_file(path, default_fs=360.0)
        m = run_full_analysis(data.signal, data.fs, cfg, data.annotations).metrics_vs_ann or {}
        if not m:
            continue
        if not rec.startswith("118e"):  # bộ thử nhiễu 118e* báo cáo riêng, không gộp
            for k in total:
                total[k] += m[k]
        rows.append(
            f"{rec},{m['TP']},{m['FP']},{m['FN']},"
            f"{m['Sensitivity_%']:.2f},{m['PPV_%']:.2f},{m['F1_%']:.2f}"
        )
    tp, fp, fn = total["TP"], total["FP"], total["FN"]
    if tp:
        rows.append(
            f"TONG_khong_gom_118e,{tp},{fp},{fn},{100 * tp / (tp + fn):.2f},"
            f"{100 * tp / (tp + fp):.2f},{200 * tp / (2 * tp + fp + fn):.2f}"
        )
    print("\n".join(rows))
    with open(os.path.join(RESULTS_DIR, "danh_gia_dinh_R.csv"), "w", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")

    print("\n=== 2. PHAN LOAI 5 NHOM BENH LY & SO SANH PC vs STM32 FLOAT32 ===")
    demo_files = [
        "01_normal_NSR.csv",
        "02_sinus_bradycardia.csv",
        "03_sinus_tachycardia.csv",
        "04_pvc_ventricular.csv",
        "05_afib_atrial_fibrillation.csv",
        "06_pac_atrial.csv",
    ]
    fig, axes = plt.subplots(3, 2, figsize=(13, 9), dpi=200)
    axes_flat = axes.ravel()

    for idx, fname in enumerate(demo_files):
        path = os.path.join(DATA_DIR, fname)
        if not os.path.exists(path):
            continue
        data = load_ecg_file(path)
        res = run_full_analysis(data.signal, data.fs, cfg)
        hil = simulate_stm32_float32_hil(res.raw_signal, res.fs, cfg, res.filtered_signal, res.r_peaks)
        print(
            f"{fname:32s} -> {res.diagnosis_code:6s} | BPM={res.bpm_mean:5.1f} | "
            f"RMSSD={res.rmssd_ms:5.1f} ms | QRS={res.qrs_width_ms:4.0f} ms | "
            f"STM32 R-match={hil.r_peak_match_pct:5.1f}%"
        )

        ax = axes_flat[idx]
        t = np.arange(len(res.filtered_signal)) / res.fs
        mask = t <= 6.0
        ax.plot(t[mask], res.filtered_signal[mask], lw=1.1, color="#1565c0")
        pks = res.r_peaks[t[res.r_peaks] <= 6.0]
        ax.scatter(t[pks], res.filtered_signal[pks], color="#d32f2f", s=22, zorder=5)
        ax.set_title(f"{res.diagnosis_label} ({res.bpm_mean:.0f} BPM, QRS {res.qrs_width_ms:.0f} ms)", fontsize=9, fontweight="bold")
        ax.set_xlabel("Thời gian (s)", fontsize=8)
        ax.grid(True, ls=":", alpha=0.6)

    fig.tight_layout()
    out_fig = os.path.join(RESULTS_DIR, "so_sanh_6_dang_benh_ly_ecg.png")
    fig.savefig(out_fig, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved comparison figure: {out_fig}")


if __name__ == "__main__":
    main()
