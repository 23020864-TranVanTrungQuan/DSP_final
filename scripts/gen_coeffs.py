"""Sinh stm32_firmware/ecg_coeffs.h từ đúng bộ lọc mà PC dùng (fs = 360 Hz)."""
import os, sys
from scipy import signal
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.stm32_bridge import design_stm32_sections

def block(name, sos):
    rows = ",\n".join("    " + ", ".join(f"{v:.9e}f" for v in (s[0], s[1], s[2], -s[4], -s[5])) for s in sos)
    return f"static const float {name}[{5 * len(sos)}] = {{\n{rows}\n}};\n"

hp, lp, notch, bp = design_stm32_sections()
with open(os.path.join(ROOT, "stm32_firmware", "ecg_coeffs.h"), "w", encoding="utf-8") as f:
    f.write("/* FILE TỰ SINH bởi scripts/gen_coeffs.py. Định dạng CMSIS: b0,b1,b2,-a1,-a2 */\n#pragma once\n")
    f.write(block("ecg_hp_coeffs", hp) + block("ecg_lp_coeffs", lp) + block("ecg_notch_coeffs", notch) + block("ecg_bp_coeffs", bp))
print("Đã sinh ecg_coeffs.h")
