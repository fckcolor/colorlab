"""Vectorized Adobe / DaVinci Resolve 3D .cube LUT Generator (1:1 Chromance.ofx parity).

Generates standard R-fastest 3D `.cube` LUTs (17³, 33³, or 65³) matching the exact
Nayatani (1997) + CIE L* inverse / Eq. 15 + Calibrated I-Line Skin Protection +
Constant-Y Radial sRGB Gamut Compression math of `Chromance.ofx` across sRGB,
Rec.709 (Gamma 2.4), Scene-Linear, and DaVinci Wide Gamut / Intermediate.
"""

from __future__ import annotations

import numpy as np

from colorlab.calibration.display import srgb_eotf, srgb_oetf
from colorlab.core.color_spaces import (
    D65_UV_PRIME,
    MATRIX_SRGB_TO_XYZ,
    MATRIX_XYZ_TO_SRGB,
    lstar_to_y,
    y_to_lstar,
)
from colorlab.models.nayatani_1997 import (
    NAYATANI_METHOD_COEFFICIENTS,
    coefficient_k_br,
    coefficient_q,
)

# DaVinci Wide Gamut, Display P3, Rec.2020 & ACES AP1 (Bradford D60->D65) <-> CIE XYZ (1:1 with early_one_kernel.hpp)
_MATRIX_DWG_TO_XYZ = np.array(
    [
        [0.7006223920936715, 0.14877481512319676, 0.10105871983480325],
        [0.27411851090664896, 0.8736318959404367, -0.14775040684708576],
        [-0.09896291288323114, -0.1378953250755433, 1.3259159887186527],
    ],
    dtype=np.float64,
)
_MATRIX_XYZ_TO_DWG = np.array(
    [
        [1.5166720420240436, -0.2814780478789692, -0.146963633236778],
        [-0.4649171012332758, 1.2514237756817124, 0.17488460886509075],
        [0.06484904706715997, 0.10913934371056988, 0.7614146215498789],
    ],
    dtype=np.float64,
)
_MATRIX_P3_TO_XYZ = np.array(
    [
        [0.4865709486482161, 0.2656676931690930, 0.1982172852343625],
        [0.2289745640697487, 0.6917385218365062, 0.0792869140937450],
        [0.0, 0.04511338185890263, 1.0439443689009757],
    ],
    dtype=np.float64,
)
_MATRIX_XYZ_TO_P3 = np.array(
    [
        [2.4934969119414254, -0.9313836179191240, -0.4027107844507169],
        [-0.8294889695615747, 1.7626640603183465, 0.0236246858419436],
        [0.0358458302437845, -0.0761723892680418, 0.9568845240076874],
    ],
    dtype=np.float64,
)
_MATRIX_2020_TO_XYZ = np.array(
    [
        [0.6369580483012912, 0.14461690358620843, 0.1688809751641721],
        [0.2627002120112670, 0.6779980715188712, 0.0593017164698620],
        [0.0, 0.02807269304908744, 1.0609850577107911],
    ],
    dtype=np.float64,
)
_MATRIX_XYZ_TO_2020 = np.array(
    [
        [1.7166511879712680, -0.3556707837763925, -0.2533662813736599],
        [-0.6666843518324890, 1.6164812366349388, 0.0157685458139111],
        [0.0176398574453108, -0.0427706132578085, 0.9421031212354739],
    ],
    dtype=np.float64,
)
_MATRIX_AP1_TO_XYZ = np.array(
    [
        [0.6522375418862884, 0.1282361359997125, 0.1699822491656705],
        [0.2676721801253367, 0.6743399888015505, 0.0579878310731124],
        [-0.0053818157663876, 0.0013690602090959, 1.0930705063171702],
    ],
    dtype=np.float64,
)
_MATRIX_XYZ_TO_AP1 = np.array(
    [
        [1.6605853264911836, -0.3152955608258708, -0.2415093276083769],
        [-0.6599260632241548, 1.6083914695660555, 0.0172985947054455],
        [0.0090025691378341, -0.0035668763903373, 0.9136433127631044],
    ],
    dtype=np.float64,
)

# DaVinci Intermediate Log constants (Blackmagic Design White Paper)
_DI_A = 0.0075
_DI_B = 7.0
_DI_C = 0.07329248
_DI_M = 10.44426855
_DI_LIN_CUT = 0.00262409
_DI_LOG_CUT = 0.02740668

# Official AMPAS ACEScct S-2016-001 constants
_ACES_X_BRK = 0.0078125
_ACES_Y_BRK = 0.155251141552511
_ACES_A = 10.5402377416545
_ACES_B = 0.0729055341958355

_SUPPORTED_SPACES = ("srgb", "rec709", "linear", "dwg", "p3", "rec2020", "acescct")


def _gamma24_eotf(v: np.ndarray) -> np.ndarray:
    return np.sign(v) * np.power(np.abs(v), 2.4)


def _gamma24_oetf(lin: np.ndarray) -> np.ndarray:
    return np.sign(lin) * np.power(np.abs(lin), 1.0 / 2.4)


def _di_eotf(v: np.ndarray) -> np.ndarray:
    return np.where(
        v <= _DI_LOG_CUT,
        v / _DI_M,
        np.exp2((v / _DI_C) - _DI_B) - _DI_A,
    )


def _di_oetf(lin: np.ndarray) -> np.ndarray:
    safe_lin = np.maximum(lin, -_DI_A + 1e-12)
    return np.where(
        lin <= _DI_LIN_CUT,
        lin * _DI_M,
        (np.log2(safe_lin + _DI_A) + _DI_B) * _DI_C,
    )


def _acescct_eotf(v: np.ndarray) -> np.ndarray:
    return np.where(
        v <= _ACES_Y_BRK,
        (v - _ACES_B) / _ACES_A,
        np.exp2(v * 17.52 - 9.72),
    )


def _acescct_oetf(lin: np.ndarray) -> np.ndarray:
    safe_lin = np.maximum(lin, 1e-12)
    return np.where(
        lin <= _ACES_X_BRK,
        _ACES_A * lin + _ACES_B,
        (np.log2(safe_lin) + 9.72) / 17.52,
    )


def _matrices_for_space(space: str) -> tuple[np.ndarray, np.ndarray]:
    if space == "dwg":
        return _MATRIX_DWG_TO_XYZ, _MATRIX_XYZ_TO_DWG
    if space == "p3":
        return _MATRIX_P3_TO_XYZ, _MATRIX_XYZ_TO_P3
    if space == "rec2020":
        return _MATRIX_2020_TO_XYZ, _MATRIX_XYZ_TO_2020
    if space == "acescct":
        return _MATRIX_AP1_TO_XYZ, _MATRIX_XYZ_TO_AP1
    return MATRIX_SRGB_TO_XYZ, MATRIX_XYZ_TO_SRGB


def _compute_skin_weight_vec(theta: np.ndarray, s_uv: np.ndarray) -> np.ndarray:
    """Calibrated I-Line skin-tone protection weight (1:1 with early_one_kernel.hpp)."""
    dtheta = (theta - 0.585 + np.pi) % (2.0 * np.pi) - np.pi
    w_hue = np.exp(-0.5 * (dtheta / 0.250) ** 2)
    u_lo = np.clip((s_uv - 0.08) / (0.22 - 0.08), 0.0, 1.0)
    w_sat_lo = u_lo * u_lo * (3.0 - 2.0 * u_lo)
    sat_ex = np.maximum(0.0, s_uv - 0.68)
    w_sat_hi = np.exp(-0.5 * (sat_ex / 0.28) ** 2)
    return w_hue * w_sat_lo * w_sat_hi


def evaluate_hk_rgb_array(
    rgb: np.ndarray,
    *,
    L_a: float = 100.0,
    strength: float = 1.0,
    skin_protect: float = 0.0,
    input_space: str = "srgb",
    output_space: str = "same",
    drt_enable: bool = True,
    method: str = "VCC",
    mode: str = "object_lstar",
    gamut_compress: bool = False,
    clip_output: bool = False,
) -> np.ndarray:
    """Apply exact Chromance.ofx HK compensation (+ optional Input->Output CST & Filmic DRT)."""
    arr = np.asarray(rgb, dtype=np.float64)
    space = input_space.lower().strip()
    if space not in _SUPPORTED_SPACES:
        space = "srgb"
    out_sp_req = output_space.lower().strip()
    out_space = out_sp_req if out_sp_req in _SUPPORTED_SPACES else space
    method_norm = str(method).upper().strip()
    method = "VAC" if method_norm == "VAC" else "VCC"
    if mode not in ("object_lstar", "luminous_ratio", "legacy_linear"):
        mode = "object_lstar"

    strength_c = float(np.clip(strength, 0.0, 3.0))
    skin_c = float(np.clip(skin_protect, 0.0, 1.0))

    # Identity fast-path when strength == 0, no gamut compression, and no CST
    if strength_c <= 0.0 and not gamut_compress and out_space == space:
        return np.clip(arr, 0.0, 1.0) if clip_output else arr.copy()

    # 1. Decode to linear RGB
    if space in ("srgb", "p3"):
        lin = srgb_eotf(arr)
    elif space in ("rec709", "rec2020"):
        lin = _gamma24_eotf(arr)
    elif space == "dwg":
        lin = _di_eotf(arr)
    elif space == "acescct":
        lin = _acescct_eotf(arr)
    else:
        lin = arr.copy()

    # 2. Linear RGB -> CIE XYZ (D65)
    m_to_xyz, _ = _matrices_for_space(space)
    m_out_to_xyz, m_xyz_to_out = _matrices_for_space(out_space)
    xyz = lin @ m_to_xyz.T
    X, Y, Z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
    denom = X + 15.0 * Y + 3.0 * Z
    valid = (Y > 1e-6) & (denom > 1e-6)

    safe_d = np.where(valid, denom, 1.0)
    up = np.where(valid, (4.0 * X) / safe_d, D65_UV_PRIME[0])
    vp = np.where(valid, (9.0 * Y) / safe_d, D65_UV_PRIME[1])
    du = up - D65_UV_PRIME[0]
    dv = vp - D65_UV_PRIME[1]
    s_uv = np.where(valid, 13.0 * np.hypot(du, dv), 0.0)
    theta = np.where((np.abs(du) + np.abs(dv)) > 1e-12, np.arctan2(dv, du), 0.0)

    k_br = float(coefficient_k_br(max(0.1, float(L_a))))
    q = coefficient_q(theta)
    a_method = NAYATANI_METHOD_COEFFICIENTS[method]
    gamma_obj = np.where(valid, np.maximum(0.25, 1.0 + (a_method * q + 0.0872 * k_br) * s_uv), 1.0)

    # 3. Luminance compensation ratio
    if mode == "object_lstar":
        y_comp = lstar_to_y(y_to_lstar(Y) / gamma_obj)
    elif mode == "luminous_ratio":
        gamma_lum = np.maximum(0.1, 0.4462 * np.power(gamma_obj + 0.3086, 3.0))
        y_comp = Y / gamma_lum
    else:
        y_comp = Y / gamma_obj

    eff_strength = np.full_like(Y, strength_c)
    if skin_c > 0.0:
        eff_strength = eff_strength * (1.0 - skin_c * _compute_skin_weight_vec(theta, s_uv))

    safe_y = np.where(valid, Y, 1.0)
    full_scale = np.where(valid, y_comp / safe_y, 1.0)
    scale = np.where(valid, np.clip(1.0 + eff_strength * (full_scale - 1.0), 0.05, 2.5), 1.0)

    # 4. Chromaticity-preserving radial scaling
    xyz_c = xyz * scale[..., np.newaxis]

    # 5. Output Color Space Transform + Optional C^1 Filmic DRT + Soft Constant-Y Gamut Map
    out_lin = xyz_c @ m_xyz_to_out.T
    in_scene = space in ("linear", "dwg", "acescct")
    out_scene = out_space in ("linear", "dwg", "acescct")
    out_unbounded = out_space in ("dwg", "acescct")

    def _radial_compress(lin_arr: np.ndarray) -> np.ndarray:
        lw = m_out_to_xyz[1]
        y_luma = np.sum(lin_arr * lw, axis=-1, keepdims=True)
        g = np.clip(y_luma, 0.0, 1.0)
        d = lin_arr - g
        tol = 1e-9
        with np.errstate(divide="ignore", invalid="ignore"):
            a_lo = np.where(d < -tol, -g / d, 1.0)
            a_hi = np.where(d > tol, (1.0 - g) / d, 1.0)
        alpha = np.clip(np.minimum(np.min(a_lo, axis=-1), np.min(a_hi, axis=-1)), 0.0, 1.0)
        return np.clip(g + alpha[..., np.newaxis] * d, 0.0, 1.0)

    if out_space != space and drt_enable and not out_scene:
        if in_scene:
            yc = np.maximum(xyz_c[..., 1], 0.0)
            y_disp = np.where(yc <= 0.18, yc, 0.18 + (0.82 * (yc - 0.18)) / ((yc - 0.18) + 0.82))
            sc = np.where(yc > 1e-6, y_disp / np.maximum(yc, 1e-12), 0.0)
            out_lin = out_lin * sc[..., np.newaxis]
            u_des = np.clip((y_disp - 0.55) / (0.98 - 0.55), 0.0, 1.0)
            desat = (u_des * u_des * (3.0 - 2.0 * u_des)) * 0.65
            out_lin = out_lin + desat[..., np.newaxis] * (y_disp[..., np.newaxis] - out_lin)
        out_lin = _radial_compress(out_lin)
    elif gamut_compress and not out_unbounded:
        out_lin = _radial_compress(out_lin)

    # 6. Encode to target output transfer function
    if out_space in ("srgb", "p3"):
        out = srgb_oetf(out_lin)
    elif out_space in ("rec709", "rec2020"):
        out = _gamma24_oetf(out_lin)
    elif out_space == "dwg":
        out = _di_oetf(out_lin)
    elif out_space == "acescct":
        out = _acescct_oetf(out_lin)
    else:
        out = out_lin
    return np.clip(out, 0.0, 1.0) if clip_output else out


def suggest_lut_filename(
    *,
    L_a: float,
    strength: float,
    skin_protect: float,
    input_space: str,
    method: str,
    size: int = 33,
    output_space: str = "same",
) -> str:
    sp_raw = str(input_space).lower().strip()
    sp = sp_raw if sp_raw in _SUPPORTED_SPACES else "srgb"
    out_req = str(output_space).lower().strip()
    sp_tag = f"{sp}_to_{out_req}" if (out_req in _SUPPORTED_SPACES and out_req != sp) else sp
    method_tag = "VAC" if str(method).upper().strip() == "VAC" else "VCC"
    size_tag = int(size) if int(size) in (17, 33, 65) else 33
    la_tag = int(round(float(L_a)))
    st_tag = int(round(float(strength) * 100.0))
    sk_tag = int(round(float(skin_protect) * 100.0))
    return f"Chromance_HK_{sp_tag}_{method_tag}_La{la_tag}_Str{st_tag}_Skin{sk_tag}_{size_tag}x.cube"


def generate_cube_lut_text(
    *,
    size: int = 33,
    L_a: float = 100.0,
    strength: float = 1.0,
    skin_protect: float = 0.0,
    input_space: str = "srgb",
    output_space: str = "same",
    drt_enable: bool = True,
    method: str = "VCC",
    mode: str = "object_lstar",
    gamut_compress: bool = False,
) -> str:
    """Generate a standards-compliant Adobe / DaVinci Resolve 3D `.cube` LUT string."""
    n = int(size)
    if n not in (17, 33, 65):
        raise ValueError(f"Unsupported 3D LUT size {n}; expected 17, 33, or 65.")

    method_clean = "VAC" if str(method).upper().strip() == "VAC" else "VCC"
    mode_raw = str(mode).strip()
    mode_clean = mode_raw if mode_raw in ("object_lstar", "luminous_ratio", "legacy_linear") else "object_lstar"

    axis = np.linspace(0.0, 1.0, n, dtype=np.float64)
    # Adobe .cube 3D ordering: R varies fastest, then G, then B
    b_grid, g_grid, r_grid = np.meshgrid(axis, axis, axis, indexing="ij")
    rgb_in = np.stack([r_grid.ravel(), g_grid.ravel(), b_grid.ravel()], axis=-1)

    rgb_out = evaluate_hk_rgb_array(
        rgb_in,
        L_a=L_a,
        strength=strength,
        skin_protect=skin_protect,
        input_space=input_space,
        output_space=output_space,
        drt_enable=drt_enable,
        method=method_clean,
        mode=mode_clean,
        gamut_compress=gamut_compress,
        clip_output=True,
    )

    sp_raw = str(input_space).lower().strip()
    sp = sp_raw if sp_raw in _SUPPORTED_SPACES else "srgb"
    out_req = str(output_space).lower().strip()
    out_sp = out_req if out_req in _SUPPORTED_SPACES else sp
    sp_hdr = f"{sp}->{out_sp}" if out_sp != sp else sp
    header = [
        f'# Generated by Chromance (Nayatani 1997 HK Compensation)',
        f'# Space={sp_hdr} DRT={int(bool(drt_enable))} Method={method_clean} Mode={mode_clean} La={float(L_a):.2f}cd/m2 Strength={float(strength)*100:.0f}% Skin={float(skin_protect)*100:.0f}% GamutCompress={int(bool(gamut_compress))}',
        f'TITLE "Chromance HK {sp_hdr.upper()} La{int(round(L_a))} {int(round(strength*100))}pct"',
        f"LUT_3D_SIZE {n}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
        "",
    ]
    rows = [f"{r:.6f} {g:.6f} {b:.6f}" for r, g, b in rgb_out]
    return "\n".join(header + rows) + "\n"
