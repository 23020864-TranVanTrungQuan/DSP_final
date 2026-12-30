/* FILE TỰ SINH bởi scripts/gen_coeffs.py. Định dạng CMSIS: b0,b1,b2,-a1,-a2 */
#pragma once
static const float ecg_hp_coeffs[5] = {
    9.938483286e-01f, -1.987696657e+00f, 9.938483286e-01f, 1.987658814e+00f, -9.877345005e-01f
};
static const float ecg_lp_coeffs[10] = {
    6.890401067e-03f, 1.378080213e-02f, 6.890401067e-03f, 9.612453444e-01f, -2.548166794e-01f,
    1.000000000e+00f, 2.000000000e+00f, 1.000000000e+00f, 1.229621471e+00f, -6.051568312e-01f
};
static const float ecg_notch_coeffs[5] = {
    9.856631004e-01f, -1.267144056e+00f, 9.856631004e-01f, 1.267144056e+00f, -9.713262007e-01f
};
static const float ecg_bp_coeffs[10] = {
    6.765413257e-03f, 1.353082651e-02f, 6.765413257e-03f, 1.791933833e+00f, -8.412220576e-01f,
    1.000000000e+00f, -2.000000000e+00f, 1.000000000e+00f, 1.919372617e+00f, -9.287446452e-01f
};
