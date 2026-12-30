"""
Native Word OMML (Office Math Markup Language) builders and inline math formatter
for python-docx reports.
"""

from __future__ import annotations

import re
from lxml import etree
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _m(tag: str, *children, **attrib):
    el = etree.Element(f"{{{M_NS}}}{tag}", attrib)
    for c in children:
        if c is not None:
            el.append(c)
    return el


def _mr(text: str, italic: bool = True, bold: bool = False):
    """OMML math run (<m:r>)."""
    r = _m("r")
    if not italic or bold:
        rpr = _m("rPr")
        if not italic:
            rpr.append(_m("nor"))
        if bold:
            # bold upright in OMML
            sty = _m("sty", **{f"{{{M_NS}}}val": "b"})
            rpr.append(sty)
        r.append(rpr)
    # Use Cambria Math explicitly for consistent rendering in Word & LibreOffice
    wrpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), "Cambria Math")
    rfonts.set(qn("w:hAnsi"), "Cambria Math")
    rfonts.set(qn("w:cs"), "Cambria Math")
    wrpr.append(rfonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "23")  # 11.5 pt
    wrpr.append(sz)
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), "23")
    wrpr.append(szCs)
    r.append(wrpr)

    t = _m("t")
    if text.startswith(" ") or text.endswith(" "):
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


def _mtext(text: str):
    """Upright normal text inside an OMML equation (units, Vietnamese words, sin/cos/mean)."""
    return _mr(text, italic=False)


def _msub(base, sub):
    return _m("sSub", _m("e", base), _m("sub", sub))


def _msup(base, sup):
    return _m("sSup", _m("e", base), _m("sup", sup))


def _msubsup(base, sub, sup):
    return _m("sSubSup", _m("e", base), _m("sub", sub), _m("sup", sup))


def _mfrac(num, den):
    return _m("f", _m("num", *([num] if not isinstance(num, (list, tuple)) else num)),
              _m("den", *([den] if not isinstance(den, (list, tuple)) else den)))


def _msqrt(*inside):
    radPr = _m("radPr", _m("degHide", **{f"{{{M_NS}}}val": "1"}))
    return _m("rad", radPr, _m("deg"), _m("e", *inside))


def _mnary(sym: str, sub, sup, *body):
    """N-ary operator such as ∑ or ∏ with proper lower/upper limits."""
    naryPr = _m(
        "naryPr",
        _m("chr", **{f"{{{M_NS}}}val": sym}),
        _m("limLoc", **{f"{{{M_NS}}}val": "undOvr"}),
    )
    return _m(
        "nary",
        naryPr,
        _m("sub", *([sub] if not isinstance(sub, (list, tuple)) else sub)),
        _m("sup", *([sup] if not isinstance(sup, (list, tuple)) else sup)),
        _m("e", *body),
    )


def _mdelim(open_ch: str, close_ch: str, *inside):
    dPr = _m(
        "dPr",
        _m("begChr", **{f"{{{M_NS}}}val": open_ch}),
        _m("endChr", **{f"{{{M_NS}}}val": close_ch}),
    )
    return _m("d", dPr, _m("e", *inside))


def add_omml_equation(doc, *elements, space_before_pt: float = 5, space_after_pt: float = 6):
    """Append a centered display equation paragraph using native Word OMML."""
    p = doc.add_paragraph(style="Normal")
    p.paragraph_format.space_before = Pt(space_before_pt)
    p.paragraph_format.space_after = Pt(space_after_pt)
    omath = _m("oMath", *elements)
    omath_para = _m("oMathPara", omath)
    p._p.append(omath_para)
    return p


def add_eq_rr_bpm(doc):
    # RR_i = (r_{i+1} - r_i) / f_s (s),  BPM_{tức thời}(i) = 60 / RR_i,  BPM_{TB} = 60 / mean(RR_i)
    return add_omml_equation(
        doc,
        _msub(_mr("RR"), _mr("i")),
        _mr(" = "),
        _mfrac([_msub(_mr("r"), _mr("i+1")), _mr(" − "), _msub(_mr("r"), _mr("i"))], _msub(_mr("f"), _mr("s"))),
        _mtext(" (s),     "),
        _msub(_mtext("BPM"), _mtext("i")),
        _mr(" = "),
        _mfrac(_mr("60"), _msub(_mr("RR"), _mr("i"))),
        _mtext(",     "),
        _msub(_mtext("BPM"), _mtext("TB")),
        _mr(" = "),
        _mfrac(_mr("60"), [_mtext("mean("), _msub(_mr("RR"), _mr("i")), _mtext(")")]),
    )


def add_eq_noise_model(doc):
    # x_raw[n] = s_ecg[n] + w_bw[n] + w_pl[n] + w_emg[n] + V_DC
    return add_omml_equation(
        doc,
        _msub(_mr("x"), _mtext("raw")), _mr("["), _mr("n"), _mr("] = "),
        _msub(_mr("s"), _mtext("ecg")), _mr("["), _mr("n"), _mr("] + "),
        _msub(_mr("w"), _mtext("bw")), _mr("["), _mr("n"), _mr("] + "),
        _msub(_mr("w"), _mtext("pl")), _mr("["), _mr("n"), _mr("] + "),
        _msub(_mr("w"), _mtext("emg")), _mr("["), _mr("n"), _mr("] + "),
        _msub(_mr("V"), _mtext("DC")),
    )


def add_eq_bilinear(doc):
    # s = (2/T_s) * (1 - z^-1)/(1 + z^-1),   Ω_c = (2/T_s) * tan(π f_c / f_s)
    return add_omml_equation(
        doc,
        _mr("s = "),
        _mfrac(_mr("2"), _msub(_mr("T"), _mr("s"))),
        _mr(" · "),
        _mfrac([_mr("1 − "), _msup(_mr("z"), _mr("−1"))], [_mr("1 + "), _msup(_mr("z"), _mr("−1"))]),
        _mtext(",     "),
        _msub(_mr("Ω"), _mr("c")),
        _mr(" = "),
        _mfrac(_mr("2"), _msub(_mr("T"), _mr("s"))),
        _mr(" · "),
        _mtext("tan"),
        _mdelim("(", ")", _mfrac([_mr("π · "), _msub(_mr("f"), _mr("c"))], _msub(_mr("f"), _mr("s")))),
    )


def add_eq_notch(doc):
    # H_notch(z) = g * (1 - 2 cos(ω_0) z^-1 + z^-2) / (1 - 2 r cos(ω_0) z^-1 + r^2 z^-2)
    return add_omml_equation(
        doc,
        _msub(_mr("H"), _mtext("notch")), _mr("("), _mr("z"), _mr(") = "),
        _mr("g · "),
        _mfrac(
            [_mr("1 − 2"), _mtext("cos"), _mdelim("(", ")", _msub(_mr("ω"), _mr("0"))), _msup(_mr("z"), _mr("−1")), _mr(" + "), _msup(_mr("z"), _mr("−2"))],
            [_mr("1 − 2"), _mr("r"), _mtext("cos"), _mdelim("(", ")", _msub(_mr("ω"), _mr("0"))), _msup(_mr("z"), _mr("−1")), _mr(" + "), _msup(_mr("r"), _mr("2")), _msup(_mr("z"), _mr("−2"))],
        ),
    )


def add_eq_biquad_tf(doc):
    # H(z) = Π_{k=1}^{K} (b_{0k} + b_{1k} z^-1 + b_{2k} z^-2) / (1 + a_{1k} z^-1 + a_{2k} z^-2)
    return add_omml_equation(
        doc,
        _mr("H(z) = "),
        _mnary(
            "∏",
            [_mr("k=1")],
            [_mr("K")],
            _mfrac(
                [_msub(_mr("b"), _mr("0k")), _mr(" + "), _msub(_mr("b"), _mr("1k")), _msup(_mr("z"), _mr("−1")), _mr(" + "), _msub(_mr("b"), _mr("2k")), _msup(_mr("z"), _mr("−2"))],
                [_mr("1 + "), _msub(_mr("a"), _mr("1k")), _msup(_mr("z"), _mr("−1")), _mr(" + "), _msub(_mr("a"), _mr("2k")), _msup(_mr("z"), _mr("−2"))],
            ),
        ),
    )


def add_eq_biquad_diff(doc):
    # y_k[n] = b_{0k} x_k[n] + b_{1k} x_k[n-1] + b_{2k} x_k[n-2] - a_{1k} y_k[n-1] - a_{2k} y_k[n-2]
    return add_omml_equation(
        doc,
        _msub(_mr("y"), _mr("k")), _mr("[n] = "),
        _msub(_mr("b"), _mr("0k")), _msub(_mr("x"), _mr("k")), _mr("[n] + "),
        _msub(_mr("b"), _mr("1k")), _msub(_mr("x"), _mr("k")), _mr("[n−1] + "),
        _msub(_mr("b"), _mr("2k")), _msub(_mr("x"), _mr("k")), _mr("[n−2] − "),
        _msub(_mr("a"), _mr("1k")), _msub(_mr("y"), _mr("k")), _mr("[n−1] − "),
        _msub(_mr("a"), _mr("2k")), _msub(_mr("y"), _mr("k")), _mr("[n−2]"),
    )


def add_eq_pan_tompkins_threshold(doc):
    add_omml_equation(
        doc,
        _msub(_mtext("TH"), _mtext("I1")),
        _mr(" = "),
        _mtext("NPKI"),
        _mr(" + 0,25 · "),
        _mdelim("(", ")", _mtext("SPKI"), _mr(" − "), _mtext("NPKI")),
        space_after_pt=3,
    )
    add_omml_equation(
        doc,
        _mtext("Nếu "), _mr("v ≥ "), _msub(_mtext("TH"), _mtext("I1")), _mtext(" (Đỉnh QRS):   SPKI ← 0,125 · "),
        _mtext("min"), _mdelim("(", ")", _mr("v, 3 · "), _mtext("SPKI")),
        _mtext(" + 0,875 · SPKI"),
        space_before_pt=2, space_after_pt=3,
    )
    return add_omml_equation(
        doc,
        _mtext("Nếu "), _mr("v < "), _msub(_mtext("TH"), _mtext("I1")), _mtext(" (Đỉnh nhiễu):  NPKI ← 0,125 · "),
        _mr("v"),
        _mtext(" + 0,875 · NPKI"),
        space_before_pt=2, space_after_pt=6,
    )


def add_eq_hrv(doc):
    add_omml_equation(
        doc,
        _mtext("SDNN = std(RR) × 1000 "), _mtext("(ms),     "),
        _msub(_mtext("CV"), _mtext("RR")),
        _mr(" = "),
        _mfrac(_msub(_mr("σ"), _mtext("RR")), _msub(_mr("μ"), _mtext("RR"))),
        space_after_pt=3,
    )
    add_omml_equation(
        doc,
        _mtext("RMSSD = "),
        _msqrt(
            _mfrac(_mr("1"), _mr("M − 2")),
            _mnary(
                "∑",
                [_mr("i=1")],
                [_mr("M−2")],
                _msup(_mdelim("(", ")", _msub(_mr("RR"), _mr("i+1")), _mr(" − "), _msub(_mr("RR"), _mr("i"))), _mr("2")),
            ),
        ),
        _mr(" × 1000 "), _mtext("(ms)"),
        space_before_pt=2, space_after_pt=3,
    )
    return add_omml_equation(
        doc,
        _mtext("pNN50 = "),
        _mfrac(
            [_mtext("Số cặp |"), _msub(_mr("RR"), _mr("i+1")), _mr(" − "), _msub(_mr("RR"), _mr("i")), _mtext("| > 0,05 s")],
            _mr("M − 2"),
        ),
        _mr(" × 100%"),
        space_before_pt=2, space_after_pt=6,
    )


def add_eq_df2t(doc):
    """Transposed Direct Form II biquad difference equations (used in ecg_detect.c)."""
    add_omml_equation(
        doc,
        _mr("y[n] = "), _msub(_mr("b"), _mr("0")), _mr("·x[n] + "), _msub(_mr("w"), _mr("1")), _mr("[n−1]"),
        space_before_pt=4, space_after_pt=2,
    )
    add_omml_equation(
        doc,
        _msub(_mr("w"), _mr("1")), _mr("[n] = "), _msub(_mr("b"), _mr("1")), _mr("·x[n] − "),
        _msub(_mr("a"), _mr("1")), _mr("·y[n] + "), _msub(_mr("w"), _mr("2")), _mr("[n−1]"),
        space_before_pt=2, space_after_pt=2,
    )
    return add_omml_equation(
        doc,
        _msub(_mr("w"), _mr("2")), _mr("[n] = "), _msub(_mr("b"), _mr("2")), _mr("·x[n] − "),
        _msub(_mr("a"), _mr("2")), _mr("·y[n]"),
        space_before_pt=2, space_after_pt=6,
    )


def add_eq_fft_hanning(doc):
    """Hanning window, Real DFT and single-sided amplitude normalization."""
    add_omml_equation(
        doc,
        _mr("w[n] = 0,5 · "),
        _mdelim("(", ")", _mr("1 − "), _mtext("cos"), _mdelim("(", ")", _mfrac([_mr("2πn")], [_mr("N − 1")]))),
        _mtext(",     "),
        _mr("0 ≤ n ≤ N − 1"),
        space_before_pt=4, space_after_pt=2,
    )
    add_omml_equation(
        doc,
        _mr("X[k] = "),
        _mnary(
            "∑",
            [_mr("n=0")],
            [_mr("N−1")],
            _mdelim("(", ")", _mr("x[n] − "), _mr("x̄")), _mr(" · w[n] · "), _msup(_mr("e"), _mr("−j2πkn/N")),
        ),
        _mtext(",     "),
        _mr("A[k] = "),
        _mfrac(_mr("2"), _mnary("∑", [_mr("n=0")], [_mr("N−1")], _mr("w[n]"))),
        _mr(" · |X[k]|"),
        space_before_pt=2, space_after_pt=6,
    )


def add_eq_metrics_aami(doc):
    """AAMI R-peak detection metrics (Se, PPV, F1), RMSE and SNR."""
    add_omml_equation(
        doc,
        _mtext("Se = "), _mfrac(_mtext("TP"), [_mtext("TP + FN")]), _mr(" × 100%,     "),
        _mtext("PPV = "), _mfrac(_mtext("TP"), [_mtext("TP + FP")]), _mr(" × 100%,     "),
        _mtext("F1 = "), _mfrac([_mr("2 · "), _mtext("Se · PPV")], [_mtext("Se + PPV")]),
        space_before_pt=4, space_after_pt=3,
    )
    return add_omml_equation(
        doc,
        _mtext("RMSE = "),
        _msqrt(_mfrac(_mr("1"), _mr("N")), _mnary("∑", [_mr("n=0")], [_mr("N−1")], _msup(_mdelim("(", ")", _msub(_mr("y"), _mtext("STM")), _mr("[n] − "), _msub(_mr("y"), _mtext("PC")), _mr("[n]")), _mr("2")))),
        _mtext(",     "),
        _msub(_mtext("SNR"), _mtext("est")), _mr(" = 10 "), _msub(_mtext("log"), _mr("10")),
        _mdelim("(", ")", _mfrac([_mtext("mean("), _msup(_mr("y"), _mr("2")), _mtext(")")], [_mtext("mean("), _msup(_mdelim("(", ")", _mr("x − y")), _mr("2")), _mtext(")")])),
        _mtext(" (dB)"),
        space_before_pt=2, space_after_pt=6,
    )


def add_eq_pearson_sqi(doc):
    """Pearson correlation coefficient used in SQI, QRS template and P-wave consistency."""
    return add_omml_equation(
        doc,
        _mr("r(u, v) = "),
        _mfrac(
            _mnary("∑", [_mr("k=1")], [_mr("L")], _mdelim("(", ")", _msub(_mr("u"), _mr("k")), _mr(" − "), _mr("ū")), _mdelim("(", ")", _msub(_mr("v"), _mr("k")), _mr(" − "), _mr("v̄"))),
            [
                _msqrt(_mnary("∑", [_mr("k=1")], [_mr("L")], _msup(_mdelim("(", ")", _msub(_mr("u"), _mr("k")), _mr(" − "), _mr("ū")), _mr("2")))),
                _mr(" · "),
                _msqrt(_mnary("∑", [_mr("k=1")], [_mr("L")], _msup(_mdelim("(", ")", _msub(_mr("v"), _mr("k")), _mr(" − "), _mr("v̄")), _mr("2")))),
            ],
        ),
        space_before_pt=4, space_after_pt=6,
    )


# ==============================================================================
# INLINE RICH MATH TOKENIZER (for body text, bullets, and table cells)
# ==============================================================================
# Ordered longest-first so compound symbols match before shorter prefixes.
_INLINE_MAP: dict[str, list[tuple[str, str]]] = {
    # Exact compound expressions -> list of (text, style_flag)
    # style_flag: "n"=normal, "i"=italic, "sub"=subscript, "isub"=italic subscript,
    #             "sup"=superscript, "isup"=italic superscript
    "|H_a(jΩ)|²": [("│", "n"), ("H", "i"), ("a", "sub"), ("(jΩ)", "i"), ("│", "n"), ("2", "sup")],
    "(Ω/Ω_c)^(2N)": [("(", "n"), ("Ω/Ω", "i"), ("c", "isub"), (")", "n"), ("2N", "isup")],
    "H(e^(jω))": [("H", "i"), ("(", "n"), ("e", "i"), ("jω", "isup"), (")", "n")],
    "H*(e^(jω))": [("H", "i"), ("*", "sup"), ("(", "n"), ("e", "i"), ("jω", "isup"), (")", "n")],
    "Y(e^(jω))": [("Y", "i"), ("(", "n"), ("e", "i"), ("jω", "isup"), (")", "n")],
    "X(e^(jω))": [("X", "i"), ("(", "n"), ("e", "i"), ("jω", "isup"), (")", "n")],
    "e^(jφ(ω))": [("e", "i"), ("jφ(ω)", "isup")],
    "e^(jω)": [("e", "i"), ("jω", "isup")],
    "∑_{i=0}^{L-1}": [("∑", "n"), ("i=0", "sub"), ("L−1", "sup")],
    "RR_trung_bình": [("RR", "i"), ("tb", "sub")],
    "RRᵢ₊₁": [("RR", "i"), ("i+1", "isub")],
    "RRᵢ": [("RR", "i"), ("i", "isub")],
    "t(Rᵢ₊₁)": [("t", "i"), ("(", "n"), ("R", "i"), ("i+1", "isub"), (")", "n")],
    "t(Rᵢ)": [("t", "i"), ("(", "n"), ("R", "i"), ("i", "isub"), (")", "n")],
    "τ_g(ω)": [("τ", "i"), ("g", "isub"), ("(ω)", "i")],
    "τ_g(f)": [("τ", "i"), ("g", "isub"), ("(f)", "i")],
    "τ_g": [("τ", "i"), ("g", "isub")],
    "φ_eff(ω)": [("φ", "i"), ("eff", "sub"), ("(ω)", "i")],
    "RR_trước": [("RR", "i"), ("trước", "sub")],
    "RR_sau": [("RR", "i"), ("sau", "sub")],
    "RR_nền": [("RR", "i"), ("nền", "sub")],
    "w[n]": [("w", "i"), ("[n]", "n")],
    "X[k]": [("X", "i"), ("[k]", "n")],
    "A[k]": [("A", "i"), ("[k]", "n")],
    "TH_I1": [("TH", "n"), ("I1", "sub")],
    "CV_RR": [("CV", "n"), ("RR", "sub")],
    "r_QRS": [("r", "i"), ("QRS", "sub")],
    "r_P": [("r", "i"), ("P", "sub")],
    "r_M": [("r", "i"), ("M", "isub")],
    "f_max": [("f", "i"), ("max", "sub")],
    "f_N": [("f", "i"), ("N", "isub")],
    "f_k": [("f", "i"), ("k", "isub")],
    "f_0": [("f", "i"), ("0", "sub")],
    "f_c": [("f", "i"), ("c", "isub")],
    "f_s": [("f", "i"), ("s", "isub")],
    "T_s": [("T", "i"), ("s", "isub")],
    "Q_c": [("Q", "i"), ("c", "isub")],
    "f₀": [("f", "i"), ("0", "sub")],
    "ω₀": [("ω", "i"), ("0", "sub")],
    "Ω_c": [("Ω", "i"), ("c", "isub")],
    "SNR_est": [("SNR", "n"), ("est", "sub")],
    "p_consistency": [("p", "i"), ("cons", "sub")],
    "x_raw[n]": [("x", "i"), ("raw", "sub"), ("[n]", "n")],
    "s_ecg[n]": [("s", "i"), ("ecg", "sub"), ("[n]", "n")],
    "w_bw[n]": [("w", "i"), ("bw", "sub"), ("[n]", "n")],
    "w_pl[n]": [("w", "i"), ("pl", "sub"), ("[n]", "n")],
    "w_emg[n]": [("w", "i"), ("emg", "sub"), ("[n]", "n")],
    "y_bp[n−1]": [("y", "i"), ("bp", "sub"), ("[n−1]", "n")],
    "y_bp[n+1]": [("y", "i"), ("bp", "sub"), ("[n+1]", "n")],
    "y_bp[n]": [("y", "i"), ("bp", "sub"), ("[n]", "n")],
    "V_DC": [("V", "i"), ("DC", "sub")],
    "z⁻¹": [("z", "i"), ("−1", "sup")],
    "b0": [("b", "i"), ("0", "sub")],
    "b1": [("b", "i"), ("1", "sub")],
    "b2": [("b", "i"), ("2", "sub")],
    "a1": [("a", "i"), ("1", "sub")],
    "a2": [("a", "i"), ("2", "sub")],
    "fs": [("f", "i"), ("s", "isub")],
    "Ts": [("T", "i"), ("s", "isub")],
    "fc": [("f", "i"), ("c", "isub")],
    "²": [("2", "sup")],
    "⁻": [("−", "sup")],
    "₁": [("1", "sub")],
    "₂": [("2", "sub")],
    "ₖ": [("k", "isub")],
    "ᵢ": [("i", "isub")],
    "₀": [("0", "sub")],
}

# Build regex ensuring standalone word boundaries for short tokens like fs, Ts, fc, b0, a1
_SHORT_TOKENS = {"fs", "Ts", "fc", "b0", "b1", "b2", "a1", "a2"}
_sorted_keys = sorted(_INLINE_MAP.keys(), key=len, reverse=True)
_parts = []
for k in _sorted_keys:
    esc = re.escape(k)
    if k in _SHORT_TOKENS:
        _parts.append(rf"(?<![A-Za-z0-9_]){esc}(?![A-Za-z0-9_])")
    else:
        _parts.append(esc)
_INLINE_RE = re.compile("|".join(_parts))

# Backticks should be stripped cleanly (e.g., `arm_fir_f32` -> arm_fir_f32)
def append_rich_math_text(p, text: str, font_pt: float | None = None, base_bold: bool = False) -> None:
    """Append text to a python-docx paragraph, rendering math symbols with proper sub/superscripts."""
    text = text.replace("`", "")
    pos = 0
    for m in _INLINE_RE.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos : m.start()])
            if base_bold:
                r.bold = True
            if font_pt is not None:
                r.font.size = Pt(font_pt)
        tok = m.group(0)
        for chunk, flag in _INLINE_MAP[tok]:
            r = p.add_run(chunk)
            if base_bold:
                r.bold = True
            if font_pt is not None:
                r.font.size = Pt(font_pt)
            if flag in ("i", "isub", "isup"):
                r.italic = True
            if flag in ("sub", "isub"):
                r.font.subscript = True
            elif flag in ("sup", "isup"):
                r.font.superscript = True
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        if base_bold:
            r.bold = True
        if font_pt is not None:
            r.font.size = Pt(font_pt)
