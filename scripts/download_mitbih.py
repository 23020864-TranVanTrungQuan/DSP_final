import numpy as np
import wfdb   # pip install wfdb

FS, LEN = 360, 30 * 360
BEATS = set("NLRBAaJSVrFejnE/fQ")
RECORDS = {"100": "N", "106": "V", "119": "V", "209": "A", "202": "AFIB", "210": "AFIB"}

for rec, target in RECORDS.items():
    sig = wfdb.rdrecord(rec, pn_dir="mitdb", channels=[0]).p_signal[:, 0]
    ann = wfdb.rdann(rec, "atr", pn_dir="mitdb")

    if target == "AFIB":   # bắt đầu tại chỗ được đánh dấu rung nhĩ
        start = next(s for s, a in zip(ann.sample, ann.aux_note) if a.startswith("(AFIB"))
    else:                  # chọn đoạn có nhiều nhịp loại cần tìm nhất
        pos = np.array([s for s, c in zip(ann.sample, ann.symbol) if c == target])
        start = max(pos, key=lambda s: np.sum((pos >= s) & (pos < s + LEN)))
    start = int(min(max(start - FS, 0), len(sig) - LEN))

    peaks = [s - start for s, c in zip(ann.sample, ann.symbol)
             if c in BEATS and start <= s < start + LEN]
    name = f"data/mit_{rec}_{target}"
    np.savetxt(f"{name}.csv", sig[start:start + LEN], fmt="%.4f")
    np.savetxt(f"{name}_ann.csv", peaks, fmt="%d")
    print("Đã lưu", name)