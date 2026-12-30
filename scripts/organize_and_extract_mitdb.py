"""
Organize project_cuoi_ki/data into:
  - 00_data_mau/                        (6 synthetic samples + 3 MIT-BIH Noise Stress Test records)
  - 01_nhip_binh_thuong_NSR/            (5 real MIT-BIH Normal Sinus Rhythm 30s segments)
  - 02_nhip_cham_nhanh_BRADY_TACHY/     (5 real MIT-BIH Bradycardia <60 BPM & Tachycardia >100 BPM segments)
  - 03_ngoai_tam_thu_that_PVC/          (5 real MIT-BIH Premature Ventricular Contraction segments)
  - 04_rung_nhi_AFIB/                   (5 real MIT-BIH Atrial Fibrillation segments)
  - 05_ngoai_tam_thu_nhi_PAC/           (4 real MIT-BIH PAC segments + A00027_AtrialPremature.mat)

Extracts directly from local mitdb-1.0.0/mit-bih-arrhythmia-database-1.0.0.
"""

from __future__ import annotations

import os
import shutil
import sys
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
import numpy as np
import wfdb

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_ROOT = os.path.dirname(PROJECT_ROOT)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
MITDB_DIR = os.path.join(WORKSPACE_ROOT, "mitdb-1.0.0", "mit-bih-arrhythmia-database-1.0.0")

sys.path.insert(0, PROJECT_ROOT)
from app.data_loader import load_ecg_file
from app.dsp_pipeline import FilterConfig, run_full_analysis

FS = 360
LEN = 30 * FS  # 30 seconds = 10,800 samples
ALL_BEATS = set("NLRBAaJSVrFejnE/fQ")

FOLDERS = {
    "sample": "00_data_mau",
    "nsr": "01_nhip_binh_thuong_NSR",
    "rate": "02_nhip_cham_nhanh_BRADY_TACHY",
    "pvc": "03_ngoai_tam_thu_that_PVC",
    "afib": "04_rung_nhi_AFIB",
    "pac": "05_ngoai_tam_thu_nhi_PAC",
}


def find_afib_window(ann, total_len: int) -> int:
    """Find a 30s window fully inside an (AFIB rhythm episode, preferring pure AFib (fewest PVC beats)."""
    intervals = []
    cur_start = None
    for s, note in zip(ann.sample, ann.aux_note):
        n = note.strip("\x00 ")
        if not n.startswith("("):
            continue
        if n.startswith("(AFIB"):
            if cur_start is None:
                cur_start = int(s)
        else:
            if cur_start is not None:
                intervals.append((cur_start, int(s)))
                cur_start = None
    if cur_start is not None:
        intervals.append((cur_start, total_len))

    v_pos = np.array([int(s) for s, c in zip(ann.sample, ann.symbol) if c in {"V", "E"}])
    best_cand = None
    best_v = 999999
    for a, b in intervals:
        if b - a < LEN:
            continue
        for cand in range(a, b - LEN + 1, 5 * FS):
            v_cnt = int(np.sum((v_pos >= cand) & (v_pos < cand + LEN)))
            if v_cnt < best_v:
                best_v = v_cnt
                best_cand = cand
                if v_cnt == 0:
                    return int(min(max(best_cand, 0), total_len - LEN))
    if best_cand is not None:
        return int(min(max(best_cand, 0), total_len - LEN))
    if intervals:
        return min(max(intervals[0][0], 0), total_len - LEN)
    return 0


def find_ectopic_window(ann, total_len: int, symbols: set[str], min_count: int = 2, max_count: int = 25) -> int:
    """Find a clean 30s window with representative ectopic beats (avoiding pure SVTA tachycardia runs for PAC)."""
    target_pos = np.array([int(s) for s, c in zip(ann.sample, ann.symbol) if c in symbols])
    if len(target_pos) == 0:
        return 0
    best_start = int(min(max(target_pos[0] - 2 * FS, 0), total_len - LEN))
    best_score = -1
    for cand in range(0, total_len - LEN, 5 * FS):
        cnt = int(np.sum((target_pos >= cand) & (target_pos < cand + LEN)))
        if min_count <= cnt <= max_count:
            if cnt > best_score:
                best_score = cnt
                best_start = cand
    if best_score < 0:
        # fallback: window with maximum count
        s0 = max(target_pos, key=lambda s: int(np.sum((target_pos >= s) & (target_pos < s + LEN))))
        best_start = int(min(max(int(s0) - FS, 0), total_len - LEN))
    return best_start


def extract_mit_segment(rec: str, start_sample: int, out_folder: str, out_stem: str) -> str:
    rec_path = os.path.join(MITDB_DIR, rec)
    record = wfdb.rdrecord(rec_path, channels=[0])
    sig = record.p_signal[:, 0]
    ann = wfdb.rdann(rec_path, "atr")

    start = int(min(max(start_sample, 0), len(sig) - LEN))
    seg = sig[start : start + LEN]
    peaks = [int(s - start) for s, c in zip(ann.sample, ann.symbol) if c in ALL_BEATS and start <= s < start + LEN]

    os.makedirs(out_folder, exist_ok=True)
    csv_path = os.path.join(out_folder, f"{out_stem}.csv")
    ann_path = os.path.join(out_folder, f"{out_stem}_ann.csv")
    np.savetxt(csv_path, seg, fmt="%.4f")
    np.savetxt(ann_path, peaks, fmt="%d")
    return csv_path


def main() -> None:
    if not os.path.isdir(MITDB_DIR):
        raise FileNotFoundError(f"Không tìm thấy thư mục MIT-BIH: {MITDB_DIR}")

    for sub in FOLDERS.values():
        os.makedirs(os.path.join(DATA_DIR, sub), exist_ok=True)

    # 1. Move synthetic & noise stress files from data/ root into 00_data_mau/
    sample_dir = os.path.join(DATA_DIR, FOLDERS["sample"])
    pac_dir = os.path.join(DATA_DIR, FOLDERS["pac"])

    for fname in list(os.listdir(DATA_DIR)):
        fpath = os.path.join(DATA_DIR, fname)
        if not os.path.isfile(fpath):
            continue
        if fname.startswith(("01_", "02_", "03_", "04_", "05_", "06_", "118e")):
            shutil.move(fpath, os.path.join(sample_dir, fname))
        elif fname == "A00027_AtrialPremature.mat":
            shutil.move(fpath, os.path.join(pac_dir, fname))
        elif fname.startswith("mit_"):
            # Remove old flat mit_*.csv files; we will regenerate clean categorized ones below
            os.remove(fpath)

    # 2. Extract 5 groups of real MIT-BIH clinical recordings
    created_files = []

    # Group 1: NSR (60 - 100 BPM pure Normal Sinus Rhythm; rec 100 uses same 41-beat window as download_mitbih.py)
    ann_100 = wfdb.rdann(os.path.join(MITDB_DIR, "100"), "atr")
    pos_100 = np.array([int(s) for s, c in zip(ann_100.sample, ann_100.symbol) if c == "N"])
    st_100 = int(max(pos_100, key=lambda s: int(np.sum((pos_100 >= s) & (pos_100 < s + LEN))))) - FS
    nsr_specs = [("100", st_100), ("103", 5 * 60 * FS), ("112", 5 * 60 * FS), ("115", 20 * 60 * FS), ("122", 10 * 60 * FS)]
    for rec, st in nsr_specs:
        p = extract_mit_segment(rec, st, os.path.join(DATA_DIR, FOLDERS["nsr"]), f"mit_{rec}_NSR")
        created_files.append(("NSR", p))

    # Group 2: Bradycardia (< 60 BPM) & Tachycardia (> 100 BPM)
    rate_specs = [
        ("117", 4 * 60 * FS, "BRADY"),
        ("123", 0 * 60 * FS, "BRADY"),
        ("231", 23 * 60 * FS, "BRADY"),
        ("213", 0 * 60 * FS, "TACHY"),
        ("215", 13 * 60 * FS, "TACHY"),
    ]
    for rec, st, tag in rate_specs:
        p = extract_mit_segment(rec, st, os.path.join(DATA_DIR, FOLDERS["rate"]), f"mit_{rec}_{tag}")
        created_files.append((tag, p))

    # Group 3: PVC (Premature Ventricular Contraction)
    for rec in ("106", "119", "200", "208", "233"):
        ann = wfdb.rdann(os.path.join(MITDB_DIR, rec), "atr")
        st = find_ectopic_window(ann, 650000, {"V"}, min_count=4, max_count=22)
        p = extract_mit_segment(rec, st, os.path.join(DATA_DIR, FOLDERS["pvc"]), f"mit_{rec}_PVC")
        created_files.append(("PVC", p))

    # Group 4: AFib (Atrial Fibrillation; rec 202 & 210 use exact (AFIB onset matching download_mitbih.py)
    for rec in ("201", "202", "210", "219", "221"):
        ann = wfdb.rdann(os.path.join(MITDB_DIR, rec), "atr")
        if rec in ("202", "210"):
            st = next(int(s) for s, a in zip(ann.sample, ann.aux_note) if a.strip("\x00 ").startswith("(AFIB")) - FS
        else:
            st = find_afib_window(ann, 650000)
        p = extract_mit_segment(rec, st, os.path.join(DATA_DIR, FOLDERS["afib"]), f"mit_{rec}_AFIB")
        created_files.append(("AFIB", p))

    # Group 5: PAC (Premature Atrial Contraction)
    for rec in ("118", "209", "220", "222"):
        ann = wfdb.rdann(os.path.join(MITDB_DIR, rec), "atr")
        st = find_ectopic_window(ann, 650000, {"A", "a"}, min_count=2, max_count=14)
        p = extract_mit_segment(rec, st, os.path.join(DATA_DIR, FOLDERS["pac"]), f"mit_{rec}_PAC")
        created_files.append(("PAC", p))

    # 3. Verify R-peak detection & diagnosis on all 24 extracted MIT-BIH files
    cfg = FilterConfig()
    print(f"{'Subfolder/File':52s} | {'Ref':6s} | {'Pred':6s} | {'BPM':5s} | {'Se%':6s} | {'PPV%':6s} | {'F1%':6s}")
    print("-" * 102)
    tot_tp = tot_fp = tot_fn = 0
    diag_match = 0
    csv_rows = ["nhom,file,nhan_chuan,chan_doan_app,bpm,rmssd_ms,qrs_ms,TP,FP,FN,Se_%,PPV_%,F1_%"]
    for ref, path in created_files:
        rel = os.path.relpath(path, DATA_DIR)
        folder_name, fname = os.path.split(rel)
        d = load_ecg_file(path)
        res = run_full_analysis(d.signal, d.fs, cfg, d.annotations)
        m = res.metrics_vs_ann or {}
        tp, fp, fn = int(m.get("TP", 0)), int(m.get("FP", 0)), int(m.get("FN", 0))
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        if res.diagnosis_code == ref:
            diag_match += 1
        print(
            f"{rel:52s} | {ref:6s} | {res.diagnosis_code:6s} | {res.bpm_mean:5.1f} | "
            f"{m.get('Sensitivity_%',0):6.2f} | {m.get('PPV_%',0):6.2f} | {m.get('F1_%',0):6.2f}"
        )
        csv_rows.append(
            f"{folder_name},{fname},{ref},{res.diagnosis_code},{res.bpm_mean:.1f},{res.rmssd_ms:.1f},"
            f"{res.qrs_width_ms:.0f},{tp},{fp},{fn},{m.get('Sensitivity_%',0):.2f},{m.get('PPV_%',0):.2f},{m.get('F1_%',0):.2f}"
        )

    se_all = 100.0 * tot_tp / (tot_tp + tot_fn)
    ppv_all = 100.0 * tot_tp / (tot_tp + tot_fp)
    f1_all = 2 * se_all * ppv_all / (se_all + ppv_all)
    csv_rows.append(
        f"TONG_HOP,24_ban_ghi_MIT_BIH,-,-,-,-,-,{tot_tp},{tot_fp},{tot_fn},{se_all:.2f},{ppv_all:.2f},{f1_all:.2f}"
    )
    out_csv = os.path.join(PROJECT_ROOT, "results", "danh_gia_24_ban_ghi_mitbih.csv")
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    with open(out_csv, "w", encoding="utf-8") as f:
        f.write("\n".join(csv_rows) + "\n")
    print("-" * 102)
    print(f"TOTAL 24 MIT-BIH SEGMENTS: TP={tot_tp}, FP={tot_fp}, FN={tot_fn} -> Se={se_all:.2f}%, PPV={ppv_all:.2f}%, F1={f1_all:.2f}%")
    print(f"Diagnosis match: {diag_match}/{len(created_files)} ({100.0*diag_match/len(created_files):.1f}%)")


if __name__ == "__main__":
    main()
