"""Unified Computational Toolchain Engine (NumPy + colour-science + SciPy + SymPy).

Connects all installed scientific libraries directly into EARLY ONE's live
analysis pipeline:
  - SymPy: analytical derivatives (dK_Br/dL_a, dL*/dY, dY_comp/dGamma) and
    verified C/DCTL code generation (sympy.ccode).
  - SciPy: statistical correlation (Pearson r, Spearman rho), RMSE/MAE,
    and Fourier curve-fitting comparing Nayatani (1997) vs. Hellwig (2022).
  - colour-science: live Hellwig & Fairchild (2022) CAM16-HK evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import colour
import numpy as np
import scipy
from scipy import optimize, stats
import sympy as sp

from colorlab.compensation.optimizer import GridAnalysisResult
from colorlab.models.hellwig_2022 import (
    Hellwig2022Result,
    compensate_hellwig_2022_radial,
    evaluate_hellwig_2022,
)

# ---------------------------------------------------------------------------
# Pre-compiled SymPy Symbolic Expressions & Auto-Generated DCTL C Snippets
# ---------------------------------------------------------------------------
_SYM_LA = sp.Symbol("L_a", positive=True)
_SYM_Y = sp.Symbol("Y", positive=True)
_SYM_G = sp.Symbol("Gamma", positive=True)
_SYM_X, _SYM_Z = sp.symbols("X Z", real=True)

_SYM_CIE_E = sp.Rational(216, 24389)
_SYM_CIE_K = sp.Rational(24389, 27)

_EXPR_KBR = sp.Rational(2717, 10000) * (
    sp.Rational(6469, 1000) + sp.Rational(6362, 1000) * _SYM_LA ** sp.Rational(4495, 10000)
) / (sp.Rational(6469, 1000) + _SYM_LA ** sp.Rational(4495, 10000))
_EXPR_DKBR_DLA = sp.diff(_EXPR_KBR, _SYM_LA)

# Exact piecewise CIE 1976 L*(Y) including the C^1 linear shadow toe (Y <= 216/24389)
_EXPR_LSTAR = sp.Piecewise(
    (_SYM_CIE_K * _SYM_Y, _SYM_Y <= _SYM_CIE_E),
    (116 * sp.cbrt(_SYM_Y) - 16, True),
)
_EXPR_DLSTAR_DY = sp.diff(_EXPR_LSTAR, _SYM_Y)

_EXPR_LSTAR_COMP = _EXPR_LSTAR / _SYM_G
_EXPR_YCOMP_OBJ = sp.Piecewise(
    (_EXPR_LSTAR_COMP / _SYM_CIE_K, _EXPR_LSTAR_COMP <= 8),
    (((_EXPR_LSTAR_COMP + 16) / 116) ** 3, True),
)
_EXPR_DYCOMP_DG = sp.diff(_EXPR_YCOMP_OBJ, _SYM_G)

_EXPR_UPRIME = 4 * _SYM_X / (_SYM_X + 15 * _SYM_Y + 3 * _SYM_Z)
_EXPR_VPRIME = 9 * _SYM_Y / (_SYM_X + 15 * _SYM_Y + 3 * _SYM_Z)

# Fast numerical evaluators compiled from exact SymPy derivatives
_FN_DKBR_DLA = sp.lambdify(_SYM_LA, _EXPR_DKBR_DLA, "numpy")
_FN_DLSTAR_DY = sp.lambdify(_SYM_Y, _EXPR_DLSTAR_DY, "numpy")
_FN_DYCOMP_DG = sp.lambdify((_SYM_Y, _SYM_G), _EXPR_DYCOMP_DG, "numpy")

# Auto-generated C/DCTL math expressions via SymPy
DCTL_SNIPPETS: dict[str, str] = {
    "k_br_c": sp.ccode(sp.N(_EXPR_KBR, 7)),
    "y_comp_lstar_c": sp.ccode(sp.N(_EXPR_YCOMP_OBJ, 7)),
    "u_prime_c": sp.ccode(_EXPR_UPRIME),
    "v_prime_c": sp.ccode(_EXPR_VPRIME),
}


def get_toolchain_versions() -> dict[str, str]:
    """Return active runtime versions of the connected scientific toolchain."""
    try:
        import pytest as _pytest  # optional dev dependency

        pytest_ver = _pytest.__version__
    except ImportError:
        pytest_ver = "not-installed"
    return {
        "numpy": np.__version__,
        "colour_science": colour.__version__,
        "scipy": scipy.__version__,
        "sympy": sp.__version__,
        "pytest": pytest_ver,
    }


@dataclass(frozen=True)
class SymbolicDiagnostics:
    """Analytical sensitivities & auto-generated DCTL C code from SymPy."""

    dk_br_dl_a: float
    dlstar_dy: float
    dy_comp_dgamma_at_1_2: float
    dctl_snippets: dict[str, str]


def compute_sympy_diagnostics(L_a: float, y_target: float) -> SymbolicDiagnostics:
    """Evaluate exact SymPy derivatives at the active viewing & luminance state."""
    la = max(0.1, float(L_a))
    yt = max(1e-6, float(y_target))
    return SymbolicDiagnostics(
        dk_br_dl_a=float(_FN_DKBR_DLA(la)),
        dlstar_dy=float(_FN_DLSTAR_DY(yt)),
        dy_comp_dgamma_at_1_2=float(_FN_DYCOMP_DG(yt, 1.2)),
        dctl_snippets=DCTL_SNIPPETS,
    )


@dataclass(frozen=True)
class ModelComparisonReport:
    """SciPy statistical & Fourier comparison between Nayatani (1997) and Hellwig (2022)."""

    hellwig: Hellwig2022Result
    rmse: float
    mae: float
    max_abs_diff: float
    mean_bias: float
    pearson_r: float
    spearman_rho: float
    peak_diff_hue_deg: float
    hues_deg: np.ndarray
    nayatani_max_chroma: np.ndarray
    hellwig_max_chroma: np.ndarray
    y_comp_nayatani_max_chroma: np.ndarray
    y_comp_hellwig_max_chroma: np.ndarray
    fourier_fit_rmse: float


def _fourier_2h(theta_rad: np.ndarray, c0: float, a1: float, b1: float, a2: float, b2: float) -> np.ndarray:
    return c0 + a1 * np.cos(theta_rad) + b1 * np.sin(theta_rad) + a2 * np.cos(2.0 * theta_rad) + b2 * np.sin(2.0 * theta_rad)


def compare_nayatani_vs_hellwig(grid_result: GridAnalysisResult) -> ModelComparisonReport:
    """Compare Nayatani (1997) against Hellwig (2022) across the active Hue × Chroma grid."""
    xyz_in = grid_result.compensation.xyz_input
    viewing = grid_result.viewing
    nay_g = grid_result.compensation.nayatani_before.gamma_obj
    eff_yb = float(viewing.surround_ratio * 100.0)
    hellwig = evaluate_hellwig_2022(xyz_in, viewing=viewing, y_b=eff_yb)
    hw_g = hellwig.gamma_j_hk

    # Exclude neutral C=0 column from correlation so constant 1.0 points don't bias stats
    diff = nay_g - hw_g
    rmse = float(np.sqrt(np.mean(diff**2)))
    mae = float(np.mean(np.abs(diff)))
    max_abs = float(np.max(np.abs(diff)))
    mean_bias = float(np.mean(diff))

    x_flat = nay_g[:, 1:].ravel()
    y_flat = hw_g[:, 1:].ravel()
    if np.std(x_flat) > 1e-12 and np.std(y_flat) > 1e-12:
        pearson_r = float(stats.pearsonr(x_flat, y_flat)[0])
        spearman_rho = float(stats.spearmanr(x_flat, y_flat)[0])
    else:
        pearson_r, spearman_rho = 1.0, 1.0

    hue_abs_max = np.max(np.abs(diff), axis=1)
    peak_hue = float(grid_result.hues_deg[int(np.argmax(hue_abs_max))])

    # Compute Hellwig 2022 radial Y_comp along max-chroma ring (fast: 24 patches)
    xyz_hw_comp, _, _ = compensate_hellwig_2022_radial(xyz_in[:, -1, :], viewing=viewing)
    y_hw_max = xyz_hw_comp[:, 1]
    y_nay_max = grid_result.compensation.y_compensated[:, -1]

    # SciPy curve_fit: 2-harmonic Fourier fit of (Nayatani - Hellwig) at max chroma
    theta_rad = np.radians(grid_result.hues_deg)
    diff_max = nay_g[:, -1] - hw_g[:, -1]
    popt, _ = optimize.curve_fit(_fourier_2h, theta_rad, diff_max, p0=[0.0, 0.0, 0.0, 0.0, 0.0])
    fit_pred = _fourier_2h(theta_rad, *popt)
    fourier_rmse = float(np.sqrt(np.mean((diff_max - fit_pred) ** 2)))

    return ModelComparisonReport(
        hellwig=hellwig,
        rmse=rmse,
        mae=mae,
        max_abs_diff=max_abs,
        mean_bias=mean_bias,
        pearson_r=pearson_r,
        spearman_rho=spearman_rho,
        peak_diff_hue_deg=peak_hue,
        hues_deg=grid_result.hues_deg,
        nayatani_max_chroma=nay_g[:, -1],
        hellwig_max_chroma=hw_g[:, -1],
        y_comp_nayatani_max_chroma=y_nay_max,
        y_comp_hellwig_max_chroma=y_hw_max,
        fourier_fit_rmse=fourier_rmse,
    )


def build_toolchain_json_payload(grid_result: GridAnalysisResult) -> dict[str, Any]:
    """Build JSON-serializable live payload for Chromance Studio /api/toolchain."""
    sym = compute_sympy_diagnostics(grid_result.viewing.L_a, grid_result.y_target)
    cmp = compare_nayatani_vs_hellwig(grid_result)
    return {
        "versions": get_toolchain_versions(),
        "sympy": {
            "dk_br_dl_a": round(sym.dk_br_dl_a, 6),
            "dlstar_dy": round(sym.dlstar_dy, 3),
            "dy_comp_dgamma_at_1_2": round(sym.dy_comp_dgamma_at_1_2, 5),
            "dctl_snippets": sym.dctl_snippets,
        },
        "scipy_hellwig_comparison": {
            "rmse": round(cmp.rmse, 4),
            "mae": round(cmp.mae, 4),
            "max_abs_diff": round(cmp.max_abs_diff, 4),
            "mean_bias": round(cmp.mean_bias, 4),
            "pearson_r": round(cmp.pearson_r, 4),
            "spearman_rho": round(cmp.spearman_rho, 4),
            "peak_diff_hue_deg": round(cmp.peak_diff_hue_deg, 1),
            "fourier_fit_rmse": round(cmp.fourier_fit_rmse, 4),
            "hues_deg": cmp.hues_deg.tolist(),
            "nayatani_gamma_max_c": [round(float(v), 4) for v in cmp.nayatani_max_chroma],
            "hellwig_gamma_max_c": [round(float(v), 4) for v in cmp.hellwig_max_chroma],
            "y_comp_nayatani": [round(float(v), 4) for v in cmp.y_comp_nayatani_max_chroma],
            "y_comp_hellwig": [round(float(v), 4) for v in cmp.y_comp_hellwig_max_chroma],
        },
    }
