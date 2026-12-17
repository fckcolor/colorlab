"""Real-time cursor-driven colorimetric sampling for EARLY ONE.

Evaluates single continuous cursor positions (Oklab Hue/Chroma, CIE 1976 u'v',
or live macOS screen sRGB pixels) and vectorized continuous hue strips using the
validated Phase 01 & Phase 02 colorlab pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np

from colorlab.calibration.display import (
    DisplayGamutPolicy,
    encode_xyz_for_srgb_display,
    srgb_eotf,
)
from colorlab.calibration.viewing_conditions import ViewingConditions
from colorlab.compensation.constraints import CompensationConstraints, GamutStrategy
from colorlab.compensation.optimizer import CompensationMode, compensate_hk
from colorlab.core.color_spaces import D65_XYZ, y_to_lstar
from colorlab.core.conversions import (
    linear_srgb_to_xyz,
    oklab_to_oklch,
    oklab_to_xyz,
    oklch_to_oklab,
    xyz_to_oklab,
)
from colorlab.core.gamut import max_in_gamut_chroma_oklab
from colorlab.core.luminance import angular_diff_deg, scale_xyz_to_luminance

SampleSource = Literal["canvas_oklch", "canvas_uv", "screen_pixel"]


def srgb_to_hex(rgb: np.ndarray | tuple[float, float, float]) -> str:
    """Convert [0, 1] sRGB triplet to #RRGGBB hex string."""
    c = np.clip(np.round(np.asarray(rgb, dtype=np.float64) * 255.0), 0, 255).astype(int)
    return f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}"


@dataclass(frozen=True)
class CursorSample:
    """Instantaneous colorimetric and HK readout at the active mouse cursor."""

    source: SampleSource
    cursor_x: float
    cursor_y: float
    hue_deg: float
    chroma: float
    chroma_nominal: float
    y_orig: float
    y_comp: float
    lstar_orig: float
    lstar_comp: float
    lstar_eq_after: float
    gamma_obj: float
    gamma_lum: float
    uv_prime: tuple[float, float]
    s_uv: float
    linear_rgb_orig: tuple[float, float, float]
    srgb_orig: tuple[float, float, float]
    srgb_comp: tuple[float, float, float]
    hex_orig: str
    hex_comp: str
    is_oog_orig: bool
    is_oog_comp: bool
    delta_c: float
    delta_h_deg: float


def _build_sample_from_xyz(
    xyz_in: np.ndarray,
    *,
    source: SampleSource,
    cursor_x: float,
    cursor_y: float,
    chroma_nominal: float,
    viewing: ViewingConditions,
    mode: CompensationMode,
    gamut_strategy: GamutStrategy,
    exact_d65: bool = True,
) -> CursorSample:
    xyz_arr = np.asarray(xyz_in, dtype=np.float64).reshape(3)
    display_policy: DisplayGamutPolicy = (
        "chroma_compress" if gamut_strategy == "chroma_compress" else "flag_only"
    )
    disp_orig = encode_xyz_for_srgb_display(xyz_arr, gamut_policy=display_policy)
    xyz_for_comp = (
        disp_orig.xyz_display if gamut_strategy == "chroma_compress" else xyz_arr
    )

    cons = CompensationConstraints(gamut_strategy=gamut_strategy)
    comp = compensate_hk(
        xyz_for_comp,
        viewing=viewing,
        mode=mode,
        constraints=cons,
        exact_d65=exact_d65,
    )
    disp_comp = encode_xyz_for_srgb_display(
        comp.xyz_constrained, gamut_policy=display_policy
    )

    oklch_orig = oklab_to_oklch(xyz_to_oklab(xyz_arr, exact_d65=exact_d65))
    oklch_comp = oklab_to_oklch(xyz_to_oklab(comp.xyz_constrained, exact_d65=exact_d65))

    hue_deg = float(oklch_orig[2])
    chroma_act = float(oklch_orig[1])
    delta_c = float(oklch_comp[1] - oklch_orig[1])
    delta_h = (
        float(angular_diff_deg(oklch_comp[2], oklch_orig[2]))
        if chroma_act > 1e-6
        else 0.0
    )

    y_o = float(xyz_arr[1])
    y_c = float(comp.y_compensated)
    uv = comp.nayatani_before.uv_prime
    srgb_o = tuple(float(v) for v in disp_orig.srgb_encoded)
    srgb_c = tuple(float(v) for v in disp_comp.srgb_encoded)
    lin_o = tuple(float(v) for v in disp_orig.linear_rgb_raw)

    return CursorSample(
        source=source,
        cursor_x=float(cursor_x),
        cursor_y=float(cursor_y),
        hue_deg=hue_deg,
        chroma=chroma_act,
        chroma_nominal=float(chroma_nominal),
        y_orig=y_o,
        y_comp=y_c,
        lstar_orig=float(y_to_lstar(y_o)),
        lstar_comp=float(y_to_lstar(y_c)),
        lstar_eq_after=float(comp.lstar_eq_after),
        gamma_obj=float(comp.nayatani_before.gamma_obj),
        gamma_lum=float(comp.nayatani_before.gamma_lum),
        uv_prime=(float(uv[0]), float(uv[1])),
        s_uv=float(comp.nayatani_before.s_uv),
        linear_rgb_orig=lin_o,  # type: ignore[arg-type]
        srgb_orig=srgb_o,       # type: ignore[arg-type]
        srgb_comp=srgb_c,       # type: ignore[arg-type]
        hex_orig=srgb_to_hex(srgb_o),
        hex_comp=srgb_to_hex(srgb_c),
        is_oog_orig=bool(disp_orig.gamut_report.oog_mask),
        is_oog_comp=bool(disp_comp.gamut_report.oog_mask),
        delta_c=delta_c,
        delta_h_deg=delta_h,
    )


def sample_oklch_point(
    hue_deg: float,
    chroma: float,
    *,
    viewing: ViewingConditions,
    mode: CompensationMode = "object_lstar",
    gamut_strategy: GamutStrategy = "flag_only",
    y_target: float = 0.18,
    L_init: float = 0.6,
    exact_d65: bool = True,
) -> CursorSample:
    """Sample an exact continuous Oklab (hue_deg, chroma) cursor coordinate."""
    h = float(hue_deg) % 360.0
    c = max(0.0, float(chroma))
    if gamut_strategy == "max_in_gamut_chroma" and c > 0.0:
        c_lim = float(
            max_in_gamut_chroma_oklab(
                np.array([h]), y_target=y_target, L_init=L_init, exact_d65=exact_d65
            )[0]
        )
        c = min(c, c_lim * 0.999)

    oklab = oklch_to_oklab(np.array([L_init, c, h], dtype=np.float64))
    xyz = scale_xyz_to_luminance(oklab_to_xyz(oklab, exact_d65=exact_d65), y_target)
    return _build_sample_from_xyz(
        xyz,
        source="canvas_oklch",
        cursor_x=c,
        cursor_y=h,
        chroma_nominal=c,
        viewing=viewing,
        mode=mode,
        gamut_strategy=gamut_strategy,
        exact_d65=exact_d65,
    )


def sample_uv_prime_point(
    u_prime: float,
    v_prime: float,
    *,
    viewing: ViewingConditions,
    mode: CompensationMode = "object_lstar",
    gamut_strategy: GamutStrategy = "flag_only",
    y_target: float = 0.18,
    exact_d65: bool = True,
) -> CursorSample:
    """Sample an exact CIE 1976 (u', v') chromaticity coordinate at luminance y_target."""
    u = float(np.clip(u_prime, 1e-4, 0.65))
    v = float(np.clip(v_prime, 1e-4, 0.65))
    denom = 6.0 * u - 16.0 * v + 12.0
    if abs(denom) < 1e-9:
        denom = 1e-9
    x = (9.0 * u) / denom
    y = max((4.0 * v) / denom, 1e-6)
    Y = float(y_target)
    X = (x / y) * Y
    Z = ((1.0 - x - y) / y) * Y
    xyz = np.array([X, Y, Z], dtype=np.float64)
    oklch = oklab_to_oklch(xyz_to_oklab(xyz, exact_d65=exact_d65))
    return _build_sample_from_xyz(
        xyz,
        source="canvas_uv",
        cursor_x=u,
        cursor_y=v,
        chroma_nominal=float(oklch[1]),
        viewing=viewing,
        mode=mode,
        gamut_strategy=gamut_strategy,
        exact_d65=exact_d65,
    )


def sample_srgb_pixel(
    srgb_01: np.ndarray | tuple[float, float, float],
    *,
    viewing: ViewingConditions,
    mode: CompensationMode = "object_lstar",
    gamut_strategy: GamutStrategy = "flag_only",
    screen_xy: tuple[float, float] = (0.0, 0.0),
    exact_d65: bool = True,
) -> CursorSample:
    """Sample a live display sRGB pixel [0, 1]^3 captured under the global cursor."""
    rgb = np.clip(np.asarray(srgb_01, dtype=np.float64).reshape(3), 0.0, 1.0)
    lin = srgb_eotf(rgb)
    xyz = linear_srgb_to_xyz(lin)
    # Guard pure black pixels along the exact D65 achromatic axis (Gamma_obj == 1.0, C == 0.0)
    if xyz[1] < 1e-6:
        xyz = 1e-6 * D65_XYZ
    oklch = oklab_to_oklch(xyz_to_oklab(xyz, exact_d65=exact_d65))
    return _build_sample_from_xyz(
        xyz,
        source="screen_pixel",
        cursor_x=float(screen_xy[0]),
        cursor_y=float(screen_xy[1]),
        chroma_nominal=float(oklch[1]),
        viewing=viewing,
        mode=mode,
        gamut_strategy=gamut_strategy,
        exact_d65=exact_d65,
    )


def evaluate_hue_strip(
    hue_deg: float,
    chroma_max: float = 0.15,
    n_steps: int = 32,
    *,
    viewing: ViewingConditions,
    mode: CompensationMode = "object_lstar",
    gamut_strategy: GamutStrategy = "flag_only",
    y_target: float = 0.18,
    L_init: float = 0.6,
    exact_d65: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized evaluation of a smooth chroma ramp at any continuous hue angle.

    Returns
    -------
    chromas : (n_steps,)
    srgb_orig : (n_steps, 3)
    srgb_comp : (n_steps, 3)
    gamma_obj : (n_steps,)
    oog_mask : (n_steps,)
    """
    h = float(hue_deg) % 360.0
    c_top = float(chroma_max)
    if gamut_strategy == "max_in_gamut_chroma":
        c_lim = float(
            max_in_gamut_chroma_oklab(
                np.array([h]), y_target=y_target, L_init=L_init, exact_d65=exact_d65
            )[0]
        )
        c_top = min(c_top, c_lim * 0.999)

    chromas = np.linspace(0.0, c_top, n_steps, dtype=np.float64)
    oklch = np.stack(
        [np.full(n_steps, L_init), chromas, np.full(n_steps, h)], axis=-1
    )
    xyz = scale_xyz_to_luminance(
        oklab_to_xyz(oklch_to_oklab(oklch), exact_d65=exact_d65), y_target
    )

    display_policy: DisplayGamutPolicy = (
        "chroma_compress" if gamut_strategy == "chroma_compress" else "flag_only"
    )
    disp_orig = encode_xyz_for_srgb_display(xyz, gamut_policy=display_policy)
    xyz_for_comp = (
        disp_orig.xyz_display if gamut_strategy == "chroma_compress" else xyz
    )
    comp = compensate_hk(
        xyz_for_comp,
        viewing=viewing,
        mode=mode,
        constraints=CompensationConstraints(gamut_strategy=gamut_strategy),
        exact_d65=exact_d65,
    )
    disp_comp = encode_xyz_for_srgb_display(
        comp.xyz_constrained, gamut_policy=display_policy
    )
    return (
        chromas,
        disp_orig.srgb_encoded,
        disp_comp.srgb_encoded,
        comp.nayatani_before.gamma_obj,
        disp_orig.gamut_report.oog_mask,
    )
