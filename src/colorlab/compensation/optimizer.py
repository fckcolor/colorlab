"""Helmholtz-Kohlrausch compensation solvers and end-to-end experiment runner."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np

from colorlab.calibration.display import (
    DisplayEncodingResult,
    DisplayGamutPolicy,
    encode_xyz_for_srgb_display,
)
from colorlab.calibration.viewing_conditions import ViewingConditions
from colorlab.compensation.constraints import (
    CompensationConstraints,
    GamutStrategy,
    apply_constraints,
)
from colorlab.core.color_spaces import lstar_to_y, y_to_lstar
from colorlab.core.conversions import (
    oklab_to_oklch,
    oklab_to_xyz,
    oklch_to_oklab,
    xyz_to_oklab,
    xyz_to_uv_prime,
)
from colorlab.core.gamut import GamutReport, max_in_gamut_chroma_oklab
from colorlab.core.luminance import (
    PipelineAuditReport,
    audit_pipeline_shifts,
    generate_oklch_grid,
    scale_xyz_to_luminance,
)
from colorlab.models.nayatani_1997 import (
    NayataniResult,
    evaluate_nayatani_1997,
    gamma_object_nayatani1997,
)

CompensationMode = Literal[
    "object_lstar", "luminous_ratio", "constant_chroma", "legacy_linear"
]


@dataclass(frozen=True)
class CompensationResult:
    """Outputs of a single HK compensation pass."""

    mode: CompensationMode
    xyz_input: np.ndarray
    xyz_compensated: np.ndarray
    xyz_constrained: np.ndarray
    nayatani_before: NayataniResult
    nayatani_after: NayataniResult
    y_target: np.ndarray
    y_compensated: np.ndarray
    lstar_target: np.ndarray
    lstar_compensated: np.ndarray
    lstar_eq_after: np.ndarray
    gamut_before_constraints: GamutReport
    chroma_retention: np.ndarray


def _solve_constant_chroma_lstar(
    xyz_input: np.ndarray,
    viewing: ViewingConditions,
    lstar_target: np.ndarray,
    exact_d65: bool = True,
    n_iter: int = 36,
) -> np.ndarray:
    """Find Oklab L at fixed (C_oklab, h_oklab) such that L*(Y) * Gamma_obj == L*_target.

    Uses vectorized bisection over Oklab lightness L in [0.0, 1.05] with exact
    black passthrough when L*_target <= 1e-9.
    """
    oklch = oklab_to_oklch(xyz_to_oklab(xyz_input, exact_d65=exact_d65))
    C_fixed = oklch[..., 1]
    h_fixed = oklch[..., 2]
    w_uv = viewing.white_uv_prime

    lo = np.zeros_like(C_fixed)
    hi = np.full_like(C_fixed, 1.05)

    for _ in range(n_iter):
        mid = 0.5 * (lo + hi)
        cand_oklab = oklch_to_oklab(np.stack([mid, C_fixed, h_fixed], axis=-1))
        cand_xyz = oklab_to_xyz(cand_oklab, exact_d65=exact_d65)
        cand_y = np.maximum(cand_xyz[..., 1], 0.0)
        cand_uv = xyz_to_uv_prime(cand_xyz, black_uv_prime=w_uv)
        cand_gamma = gamma_object_nayatani1997(
            cand_uv, w_uv, L_a=viewing.L_a, method=viewing.method
        )
        cand_lstar_eq = y_to_lstar(cand_y) * cand_gamma
        too_bright = cand_lstar_eq > lstar_target
        hi = np.where(too_bright, mid, hi)
        lo = np.where(too_bright, lo, mid)

    L_sol = 0.5 * (lo + hi)
    sol_oklab = oklch_to_oklab(np.stack([L_sol, C_fixed, h_fixed], axis=-1))
    sol_xyz = oklab_to_xyz(sol_oklab, exact_d65=exact_d65)
    is_black = np.asarray(lstar_target, dtype=np.float64) <= 1e-9
    return np.where(is_black[..., np.newaxis], 0.0, sol_xyz)


def compensate_hk(
    xyz: np.ndarray,
    viewing: ViewingConditions,
    mode: CompensationMode = "object_lstar",
    constraints: CompensationConstraints | None = None,
    exact_d65: bool = True,
) -> CompensationResult:
    """Apply mathematically validated Nayatani (1997) HK compensation to CIE XYZ.

    Modes
    -----
    - "object_lstar": Exact inverse of Nayatani object-color equation
      L*_eq = Gamma_obj * L*. Sets L*_comp = L*_target / Gamma_obj, inverts
      CIE L* -> Y_comp, and scales XYZ radially (preserving u'v' and Oklab hue).
    - "luminous_ratio": Uses Nayatani Eq. 15 luminous ratio Gamma_lum =
      0.4462 * (Gamma_obj + 0.3086)^3 and sets Y_comp = Y_target / Gamma_lum.
    - "constant_chroma": Vectorized 1D solver holding Oklab (C, h) fixed while
      adjusting Oklab L so that L*(Y) * Gamma_obj(u', v') == L*_target.
    """
    arr = np.asarray(xyz, dtype=np.float64)
    cons = constraints if constraints is not None else CompensationConstraints()
    y_in = arr[..., 1].copy()
    lstar_in = y_to_lstar(y_in)
    nay_before = evaluate_nayatani_1997(arr, viewing)

    if mode == "object_lstar":
        lstar_comp = lstar_in / nay_before.gamma_obj
        y_comp = lstar_to_y(lstar_comp)
        safe_y = np.where(np.abs(y_in) > 1e-15, y_in, 1.0)
        scale = np.where(np.abs(y_in) > 1e-15, y_comp / safe_y, 0.0)
        xyz_comp = arr * scale[..., np.newaxis]
    elif mode == "luminous_ratio":
        y_comp = y_in / nay_before.gamma_lum
        safe_y = np.where(np.abs(y_in) > 1e-15, y_in, 1.0)
        scale = np.where(np.abs(y_in) > 1e-15, y_comp / safe_y, 0.0)
        xyz_comp = arr * scale[..., np.newaxis]
    elif mode == "constant_chroma":
        xyz_comp = _solve_constant_chroma_lstar(
            arr, viewing, lstar_in, exact_d65=exact_d65
        )
    elif mode == "legacy_linear":
        # Kept strictly as a diagnostic comparison baseline against Phase 01's
        # naive XYZ / Gamma_obj approximation (under-compensates CIE L* ~3x).
        y_comp = y_in / nay_before.gamma_obj
        safe_y = np.where(np.abs(y_in) > 1e-15, y_in, 1.0)
        scale = np.where(np.abs(y_in) > 1e-15, y_comp / safe_y, 0.0)
        xyz_comp = arr * scale[..., np.newaxis]
    else:
        raise ValueError(
            f"Unknown compensation mode {mode!r}; expected "
            "'object_lstar', 'luminous_ratio', 'constant_chroma', or 'legacy_linear'."
        )

    xyz_cons, gamut_before, alpha = apply_constraints(xyz_comp, cons)
    nay_after = evaluate_nayatani_1997(xyz_cons, viewing)
    y_after = xyz_cons[..., 1]
    lstar_after = y_to_lstar(y_after)
    lstar_eq_after = lstar_after * nay_after.gamma_obj

    return CompensationResult(
        mode=mode,
        xyz_input=arr,
        xyz_compensated=xyz_comp,
        xyz_constrained=xyz_cons,
        nayatani_before=nay_before,
        nayatani_after=nay_after,
        y_target=y_in,
        y_compensated=y_after,
        lstar_target=lstar_in,
        lstar_compensated=lstar_after,
        lstar_eq_after=lstar_eq_after,
        gamut_before_constraints=gamut_before,
        chroma_retention=alpha,
    )


@dataclass(frozen=True)
class GridAnalysisResult:
    """Complete output of an EARLY ONE 2D Hue × Chroma HK analysis run."""

    hues_deg: np.ndarray
    chromas: np.ndarray
    chroma_matrix: np.ndarray
    oklch_initial: np.ndarray
    xyz_initial: np.ndarray
    xyz_y_scaled: np.ndarray
    compensation: CompensationResult
    display_orig: DisplayEncodingResult
    display_comp: DisplayEncodingResult
    audit: PipelineAuditReport
    viewing: ViewingConditions
    y_target: float
    gamut_strategy: GamutStrategy


def run_hk_grid_analysis(
    *,
    viewing: ViewingConditions,
    mode: CompensationMode = "object_lstar",
    gamut_strategy: GamutStrategy = "flag_only",
    n_hues: int = 24,
    n_chromas: int = 8,
    L_init: float = 0.6,
    chroma_max: float = 0.15,
    y_target: float = 0.18,
    exact_d65: bool = True,
) -> GridAnalysisResult:
    """Execute the full validated Phase 01 + Phase 02 pipeline on a Hue × Chroma grid."""
    hues, chromas, oklch_init, oklab_init = generate_oklch_grid(
        n_hues=n_hues, n_chromas=n_chromas, L_init=L_init, chroma_max=chroma_max
    )

    if gamut_strategy == "max_in_gamut_chroma":
        c_max_per_hue = max_in_gamut_chroma_oklab(
            hues, y_target=y_target, L_init=L_init, exact_d65=exact_d65
        )
        c_cap = np.minimum(chroma_max, c_max_per_hue * 0.999)
        frac = np.linspace(0.0, 1.0, n_chromas, dtype=np.float64)
        chroma_matrix = c_cap[:, np.newaxis] * frac[np.newaxis, :]
        H = np.broadcast_to(hues[:, np.newaxis], chroma_matrix.shape)
        L = np.full_like(chroma_matrix, float(L_init))
        oklch_init = np.stack([L, chroma_matrix, H], axis=-1)
        oklab_init = oklch_to_oklab(oklch_init)
    else:
        chroma_matrix = oklch_init[..., 1].copy()

    xyz_init = oklab_to_xyz(oklab_init, exact_d65=exact_d65)
    xyz_scaled = scale_xyz_to_luminance(xyz_init, y_target=y_target)

    # For "chroma_compress", compress input patches as well so original and
    # compensated comparisons share strictly in-gamut starting stimuli.
    display_policy: DisplayGamutPolicy = (
        "chroma_compress" if gamut_strategy == "chroma_compress" else "flag_only"
    )
    if gamut_strategy == "chroma_compress":
        xyz_for_comp = encode_xyz_for_srgb_display(
            xyz_scaled, gamut_policy="chroma_compress"
        ).xyz_display
    else:
        xyz_for_comp = xyz_scaled

    constraints = CompensationConstraints(gamut_strategy=gamut_strategy)
    comp = compensate_hk(
        xyz_for_comp,
        viewing=viewing,
        mode=mode,
        constraints=constraints,
        exact_d65=exact_d65,
    )

    disp_orig = encode_xyz_for_srgb_display(xyz_scaled, gamut_policy=display_policy)
    disp_comp = encode_xyz_for_srgb_display(
        comp.xyz_constrained, gamut_policy=display_policy
    )

    audit = audit_pipeline_shifts(
        xyz_initial=xyz_init,
        xyz_y_scaled=xyz_scaled,
        xyz_compensated=comp.xyz_constrained,
        xyz_display_orig=disp_orig.xyz_display,
        xyz_display_comp=disp_comp.xyz_display,
        gamma_obj_after_comp=comp.nayatani_after.gamma_obj,
        y_target=y_target,
        exact_d65=exact_d65,
    )

    return GridAnalysisResult(
        hues_deg=hues,
        chromas=chromas,
        chroma_matrix=chroma_matrix,
        oklch_initial=oklch_init,
        xyz_initial=xyz_init,
        xyz_y_scaled=xyz_scaled,
        compensation=comp,
        display_orig=disp_orig,
        display_comp=disp_comp,
        audit=audit,
        viewing=viewing,
        y_target=y_target,
        gamut_strategy=gamut_strategy,
    )
