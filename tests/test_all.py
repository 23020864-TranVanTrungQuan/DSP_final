"""Kiểm thử hồi quy. Chạy: python tests/test_all.py  (đối chiếu C cần gcc, không có thì bỏ qua)."""
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache

import numpy as np
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.data_loader import load_ecg_file
from app.dsp_pipeline import FilterConfig, run_full_analysis
from app.stm32_bridge import StreamDetector, _prepare, design_stm32_sections, simulate_stm32_float32_hil

# Bộ kiểm thử không in được tiếng Việt trên một số cửa sổ lệnh Windows cũ
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SYNTHETIC = {
    "01_normal_NSR.csv": "NSR",
    "02_sinus_bradycardia.csv": "BRADY",
    "03_sinus_tachycardia.csv": "TACHY",
    "04_pvc_ventricular.csv": "PVC",
    "05_afib_atrial_fibrillation.csv": "AFIB",
    "06_pac_atrial.csv": "PAC",
}


class Skip(Exception):
    pass


def _find_data_file(name: str) -> str:
    data_root = os.path.join(ROOT, "data")
    direct = os.path.join(data_root, name)
    if os.path.exists(direct):
        return direct
    # Legacy alias mapping (e.g. mit_100_N.csv -> mit_100_NSR.csv)
    aliases = {
        "mit_100_N.csv": "mit_100_NSR.csv",
        "mit_106_V.csv": "mit_106_PVC.csv",
        "mit_119_V.csv": "mit_119_PVC.csv",
        "mit_209_A.csv": "mit_209_PAC.csv",
    }
    targets = {name, aliases.get(name, name)}
    for dirpath, _, filenames in os.walk(data_root):
        for fn in filenames:
            if fn in targets:
                return os.path.join(dirpath, fn)
    raise FileNotFoundError(f"Không tìm thấy {name} trong {data_root}")


@lru_cache(maxsize=None)
def load(name):
    return load_ecg_file(_find_data_file(name))


@lru_cache(maxsize=None)
def analyze(name):
    d = load(name)
    return run_full_analysis(d.signal, d.fs)


def test_synthetic_labels():
    got = {name: analyze(name).diagnosis_code for name in SYNTHETIC}
    wrong = {n: f"{got[n]} (cần {e})" for n, e in SYNTHETIC.items() if got[n] != e}
    assert not wrong, wrong


def test_spike_does_not_blind_detector():
    x = load("mit_100_N.csv").signal.copy()
    x[5000:5020] += 5
    r = run_full_analysis(x, 360)
    assert len(r.r_peaks) == 41 and r.diagnosis_code == "NSR", (len(r.r_peaks), r.diagnosis_code)


def test_nan_sample():
    x = load("01_normal_NSR.csv").signal.copy()
    x[1000] = np.nan
    code = run_full_analysis(x, 360).diagnosis_code
    assert code == "NSR", code


def test_noise_is_rejected():
    rng = np.random.default_rng(0)
    codes = [run_full_analysis(rng.normal(0, 1, 3600), 360).diagnosis_code for _ in range(5)]
    assert codes == ["NOISY"] * 5, codes


def test_stm32_sim_matches_pc():
    for name in ("01_normal_NSR.csv", "mit_100_N.csv", "mit_106_V.csv", "mit_209_A.csv"):
        d, r = load(name), analyze(name)
        h = simulate_stm32_float32_hil(d.signal, d.fs, FilterConfig(), r.filtered_signal, r.r_peaks)
        print(f"    {name}: khớp R {h.r_peak_match_pct:.1f}%")
        assert h.r_peak_match_pct >= 90, (name, h.r_peak_match_pct)


def test_c_equals_python():
    gcc = shutil.which("gcc")
    if not gcc:
        raise Skip("không có gcc")
    # Đặt thư mục gcc lên đầu PATH để gcc tìm đúng DLL (MSYS2), không ảnh hưởng Python đang chạy
    env = dict(os.environ, PATH=os.path.dirname(gcc) + os.pathsep + os.environ.get("PATH", ""))
    fw = os.path.join(ROOT, "stm32_firmware")
    with tempfile.TemporaryDirectory() as tmp:
        exe = os.path.join(tmp, "det.exe" if os.name == "nt" else "det")
        build = subprocess.run(
            [gcc, "-O2", "-Wall", "-Werror", "-I", fw, os.path.join(fw, "ecg_detect.c"),
             os.path.join(ROOT, "tests", "harness.c"), "-o", exe, "-lm"],
            env=env, capture_output=True, text=True, errors="replace",
        )
        assert build.returncode == 0, f"gcc lỗi {build.returncode}: {build.stderr.strip() or '(không có thông báo)'}"

        sections = design_stm32_sections()[:3]
        for name in ("mit_100_N.csv", "mit_119_V.csv", "mit_210_AFIB.csv", "118e12.csv"):
            y = _prepare(load(name).signal, 360)
            for sos in sections:
                y = signal.sosfilt(sos.astype(np.float32), y).astype(np.float32)
            out = subprocess.run([exe], input=y.tobytes(), capture_output=True, check=True, env=env)
            c = [int(v) for v in out.stdout.split()]
            d = StreamDetector()
            for v in y:
                d.push(v)
            d.flush()
            same = sum(any(abs(a - b) <= 2 for b in c) for a in d.peaks)
            print(f"    {name}: C {len(c)} đỉnh, Python {len(d.peaks)}, trùng {same}")
            assert len(c) == len(d.peaks) == same, f"{name}: C và Python không khớp"


def test_p_wave_sinus_vs_svt():
    for name in ("01_normal_NSR.csv", "02_sinus_bradycardia.csv", "03_sinus_tachycardia.csv",
                 "mit_117_BRADY.csv", "mit_213_TACHY.csv"):
        r = analyze(name)
        assert r.p_wave is not None and r.p_wave.present, (name, r.p_wave)
        assert "xoang" in r.diagnosis_label.lower(), (name, r.diagnosis_label)

    for name in ("05_afib_atrial_fibrillation.csv", "mit_221_AFIB.csv"):
        r = analyze(name)
        assert r.p_wave is not None and not r.p_wave.present, (name, r.p_wave)

    # Nhịp nhanh đều 130 BPM không sóng P -> phải gắn nghi nhịp nhanh trên thất (SVT)
    fs = 360.0
    t = np.arange(int(12 * fs)) / fs
    svt = np.zeros_like(t)
    c = 0.45
    while c < 11.5:
        svt += (
            -0.15 * np.exp(-0.5 * ((t - (c - 0.038)) / 0.010) ** 2)
            + 1.20 * np.exp(-0.5 * ((t - c) / 0.013) ** 2)
            - 0.25 * np.exp(-0.5 * ((t - (c + 0.038)) / 0.011) ** 2)
            + 0.28 * np.exp(-0.5 * ((t - (c + 0.22)) / 0.048) ** 2)
        )
        c += 0.46
    svt += np.random.default_rng(7).normal(0, 0.025, len(t))
    r_svt = run_full_analysis(svt, fs)
    assert r_svt.diagnosis_code == "TACHY", r_svt.diagnosis_code
    assert r_svt.p_wave is not None and not r_svt.p_wave.present, r_svt.p_wave
    assert "trên thất" in r_svt.diagnosis_label.lower(), r_svt.diagnosis_label


def test_notch_60hz_suppression():
    d = load("01_normal_NSR.csv")
    t = np.arange(len(d.signal)) / d.fs
    noisy_60 = d.signal + 0.25 * np.sin(2 * np.pi * 60.0 * t)
    r = run_full_analysis(noisy_60, d.fs, FilterConfig(notch_hz=60.0))
    freqs, mag_raw = r.fft_freqs, r.fft_mag_raw
    _, mag_filt = r.fft_freqs, r.fft_mag_filtered
    band = (freqs >= 59.0) & (freqs <= 61.0)
    atten_db = 20.0 * np.log10((np.max(mag_raw[band]) + 1e-12) / (np.max(mag_filt[band]) + 1e-12))
    print(f"    Notch 60 Hz suy giảm: {atten_db:.1f} dB")
    assert atten_db > 25.0 and r.diagnosis_code == "NSR", (atten_db, r.diagnosis_code)


def main():
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    count = {"PASS": 0, "FAIL": 0, "SKIP": 0}
    for name, fn in tests:
        try:
            fn()
            status, detail = "PASS", ""
        except Skip as e:
            status, detail = "SKIP", str(e)
        except Exception as e:
            status, detail = "FAIL", f"{type(e).__name__}: {e}"
        count[status] += 1
        print(status, name, detail)
    print(f"\n{count['PASS']} đạt, {count['FAIL']} lỗi, {count['SKIP']} bỏ qua")
    return 1 if count["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())