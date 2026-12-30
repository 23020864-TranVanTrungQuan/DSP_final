"""
Đánh giá chẩn đoán trên bản ghi MIT-BIH chưa dùng khi chỉnh luật.
Đoạn cắt cố định (phút 5, 15, 25, mỗi đoạn 30 s) để không chọn đoạn đẹp.
Chạy: python scripts/evaluate_new_records.py   (cần: pip install "wfdb[cloud]")
"""
import os
import sys

import numpy as np
import wfdb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.dsp_pipeline import run_full_analysis

RECORDS = ["101", "103", "200", "201", "220", "232", "233"]
MINUTES = [5, 15, 25]
FS, LEN = 360, 30 * 360
NORMAL, PVC, PAC = set("NLRej"), set("VE"), set("AaJS")


def reference_label(ann, start):
    """Nhãn tham chiếu của đoạn, suy từ nhãn chuyên gia. None = ngoài phạm vi app."""
    end = start + LEN
    rhythm, last, time_in = "", start, {}
    for s, note in zip(ann.sample, ann.aux_note):
        note = note.strip("\x00 ")
        if not note.startswith("(") or s >= end:
            continue
        if s > start:
            time_in[rhythm] = time_in.get(rhythm, 0) + s - last
            last = s
        rhythm = note
    time_in[rhythm] = time_in.get(rhythm, 0) + end - last
    if time_in.get("(AFIB", 0) > LEN / 2:
        return "AFIB"
    if time_in.get("(AFL", 0) + time_in.get("(VT", 0) + time_in.get("(P", 0) > LEN / 2:
        return None

    beats = [(s, c) for s, c in zip(ann.sample, ann.symbol) if start <= s < end and c in NORMAL | PVC | PAC]
    if len(beats) < 3:
        return None
    if any(c in PVC for _, c in beats):
        return "PVC"
    if any(c in PAC for _, c in beats):
        return "PAC"
    bpm = 60.0 * FS / float(np.mean(np.diff([s for s, _ in beats])))
    return "BRADY" if bpm < 60 else "TACHY" if bpm > 100 else "NSR"


# 7 bản ghi chưa dùng khi chỉnh luật; chạy với tham số --chua-xem để chấm
UNSEEN = ["105", "114", "205", "209", "219", "222", "223"]


def main():
    unseen = "--chua-xem" in sys.argv
    rows = []
    for rec in UNSEEN if unseen else RECORDS:
        sig = wfdb.rdrecord(rec, pn_dir="mitdb", channels=[0]).p_signal[:, 0]
        ann = wfdb.rdann(rec, "atr", pn_dir="mitdb")
        for minute in MINUTES:
            start = minute * 60 * FS
            truth = reference_label(ann, start)
            if truth is None:
                continue
            pred = run_full_analysis(sig[start : start + LEN], FS).diagnosis_code
            rows.append((rec, minute, truth, pred))
            print(f"{rec} phút {minute:2d}: chuẩn={truth:6s} app={pred:6s} {'đúng' if truth == pred else 'SAI'}")

    if not rows:
        print("Không có đoạn nào để đánh giá.")
        return
    print(f"\nĐúng {sum(t == p for _, _, t, p in rows)}/{len(rows)} đoạn")
    print("\nTừng loại (Se = bắt được bao nhiêu, PPV = báo ra đúng bao nhiêu):")
    for label in sorted({t for _, _, t, _ in rows} | {p for _, _, _, p in rows}):
        tp = sum(t == label == p for _, _, t, p in rows)
        n_true = sum(t == label for _, _, t, _ in rows)
        n_pred = sum(p == label for _, _, _, p in rows)
        se = f"{tp}/{n_true}" if n_true else "-"
        ppv = f"{tp}/{n_pred}" if n_pred else "-"
        print(f"  {label:6s} Se={se:6s} PPV={ppv}")

    out = os.path.join(ROOT, "results", "danh_gia_chua_xem.csv" if unseen else "danh_gia_ban_ghi_moi.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("ban_ghi,phut,chuan,app\n")
        f.writelines(f"{r},{m},{t},{p}\n" for r, m, t, p in rows)
    print("\nĐã lưu", out)


if __name__ == "__main__":
    main()
