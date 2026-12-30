"""
Generate realistic synthetic ECG recordings (fs = 360 Hz, duration = 12 s) with
baseline wander (0.25 Hz), 50 Hz powerline noise, and EMG noise for all 5
pathologies, and copy real MIT-BIH / PhysioNet files from ../ECGdataset into data/.
"""

from __future__ import annotations

import os
import shutil
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
PARENT_ECG_DIR = os.path.join(os.path.dirname(PROJECT_ROOT), "ECGdataset")


def _gauss(t: np.ndarray, mu: float, sigma: float, amp: float) -> np.ndarray:
    return amp * np.exp(-0.5 * ((t - mu) / sigma) ** 2)


def _synth_ecg(
    beat_specs: list[tuple[float, str]],
    duration: float = 12.0,
    fs: float = 360.0,
    add_afib_fwaves: bool = False,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n = int(round(duration * fs))
    t = np.arange(n) / fs
    clean = np.zeros(n, dtype=np.float64)

    if add_afib_fwaves:
        clean += (
            0.055 * np.sin(2 * np.pi * 5.7 * t)
            + 0.040 * np.sin(2 * np.pi * 7.8 * t + 1.1)
            + 0.030 * np.sin(2 * np.pi * 9.2 * t + 2.3)
        )

    for c, btype in beat_specs:
        if btype == "N":
            clean += _gauss(t, c - 0.16, 0.028, 0.14)   # P
            clean += _gauss(t, c - 0.038, 0.010, -0.15) # Q
            clean += _gauss(t, c, 0.013, 1.20)          # R
            clean += _gauss(t, c + 0.038, 0.011, -0.25) # S
            clean += _gauss(t, c + 0.22, 0.048, 0.28)   # T
        elif btype == "PAC":
            # Premature atrial beat: abnormal P, normal narrow QRS
            clean += _gauss(t, c - 0.14, 0.025, -0.10)  # Inverted/premature P
            clean += _gauss(t, c - 0.036, 0.010, -0.14)
            clean += _gauss(t, c, 0.013, 1.12)
            clean += _gauss(t, c + 0.036, 0.011, -0.22)
            clean += _gauss(t, c + 0.21, 0.045, 0.26)
        elif btype == "AF":
            # No P wave, narrow QRS
            clean += _gauss(t, c - 0.035, 0.010, -0.12)
            clean += _gauss(t, c, 0.013, 1.10)
            clean += _gauss(t, c + 0.036, 0.011, -0.20)
            clean += _gauss(t, c + 0.20, 0.045, 0.22)
        elif btype == "PVC":
            # No P wave, wide bizarre QRS (> 140 ms) + discordant T
            clean += _gauss(t, c - 0.02, 0.034, 1.38)
            clean += _gauss(t, c + 0.065, 0.042, -0.95)
            clean += _gauss(t, c + 0.24, 0.060, -0.35)

    # Realistic biomedical noise: baseline wander + 50 Hz mains + EMG
    baseline = 0.24 * np.sin(2 * np.pi * 0.25 * t) + 0.10 * np.cos(2 * np.pi * 0.12 * t)
    mains_50hz = 0.11 * np.sin(2 * np.pi * 50.0 * t + 0.4)
    emg = rng.normal(0.0, 0.035, size=n)
    noisy = clean + baseline + mains_50hz + emg
    return t, noisy


def _save_csv(filename: str, t: np.ndarray, sig: np.ndarray) -> None:
    path = os.path.join(DATA_DIR, filename)
    arr = np.column_stack([t, sig])
    np.savetxt(path, arr, delimiter=",", header="time_s,ecg_mv", comments="", fmt="%.6f")
    print(f"Created: {path}")


def main() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    fs = 360.0
    rng = np.random.default_rng(100)

    # 1. Normal Sinus Rhythm (~74 BPM, RR ~ 0.81 s)
    beats_nsr = []
    cur = 0.6
    while cur < 11.4:
        beats_nsr.append((cur, "N"))
        cur += 0.81 + rng.normal(0, 0.012)
    _save_csv("01_normal_NSR.csv", *_synth_ecg(beats_nsr, fs=fs, seed=1))

    # 2. Sinus Bradycardia (~48 BPM, RR ~ 1.25 s)
    beats_brady = []
    cur = 0.8
    while cur < 11.3:
        beats_brady.append((cur, "N"))
        cur += 1.25 + rng.normal(0, 0.018)
    _save_csv("02_sinus_bradycardia.csv", *_synth_ecg(beats_brady, fs=fs, seed=2))

    # 3. Sinus Tachycardia (~124 BPM, RR ~ 0.484 s)
    beats_tachy = []
    cur = 0.45
    while cur < 11.5:
        beats_tachy.append((cur, "N"))
        cur += 0.484 + rng.normal(0, 0.008)
    _save_csv("03_sinus_tachycardia.csv", *_synth_ecg(beats_tachy, fs=fs, seed=3))

    # 4. Premature Ventricular Contraction (PVC) - premature wide QRS + compensatory pause
    beats_pvc = [
        (0.60, "N"), (1.42, "N"), (2.24, "N"),
        (2.74, "PVC"), (3.88, "N"),  # Early beat (0.50 s) + pause (1.14 s)
        (4.70, "N"), (5.52, "N"), (6.34, "N"),
        (6.82, "PVC"), (7.98, "N"),
        (8.80, "N"), (9.62, "N"), (10.44, "N"), (11.26, "N"),
    ]
    _save_csv("04_pvc_ventricular.csv", *_synth_ecg(beats_pvc, fs=fs, seed=4))

    # 5. Atrial Fibrillation (AFib) - irregularly irregular RR + f-waves
    afib_rrs = [0.44, 0.78, 0.51, 0.92, 0.42, 0.67, 0.85, 0.46, 0.59, 0.95, 0.43, 0.72, 0.53, 0.88, 0.47, 0.65]
    beats_afib = []
    cur = 0.50
    for rr in afib_rrs:
        if cur >= 11.4:
            break
        beats_afib.append((cur, "AF"))
        cur += rr
    _save_csv("05_afib_atrial_fibrillation.csv", *_synth_ecg(beats_afib, fs=fs, add_afib_fwaves=True, seed=5))

    # 6. Premature Atrial Contraction (PAC) - early narrow QRS
    beats_pac = [
        (0.60, "N"), (1.42, "N"), (2.24, "N"),
        (2.78, "PAC"), (3.72, "N"),
        (4.54, "N"), (5.36, "N"), (6.18, "N"),
        (6.70, "PAC"), (7.64, "N"),
        (8.46, "N"), (9.28, "N"), (10.10, "N"), (10.92, "N"),
    ]
    _save_csv("06_pac_atrial.csv", *_synth_ecg(beats_pac, fs=fs, seed=6))

    # Copy real MIT-BIH & PhysioNet files from workspace ECGdataset if available
    if os.path.isdir(PARENT_ECG_DIR):
        to_copy = [
            "118e00.csv", "118e00_ann.csv",
            "118e12.csv", "118e12_ann.csv",
            "118e24.csv", "118e24_ann.csv",
            "A00027_AtrialPremature.mat",
        ]
        for fname in to_copy:
            src = os.path.join(PARENT_ECG_DIR, fname)
            dst = os.path.join(DATA_DIR, fname)
            if os.path.exists(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)
                print(f"Copied real dataset: {dst}")


if __name__ == "__main__":
    main()
