"""Validation tests for the connected scientific toolchain (Hellwig 2022 + SciPy + SymPy)."""

from __future__ import annotations

import numpy as np

from colorlab.analysis import (
    build_toolchain_json_payload,
    compare_nayatani_vs_hellwig,
    compute_sympy_diagnostics,
    get_toolchain_versions,
)
from colorlab.calibration import BRIGHT_DISPLAY_100
from colorlab.compensation import run_hk_grid_analysis
from colorlab.core import D65_XYZ, oklab_to_xyz, oklch_to_oklab, scale_xyz_to_luminance
from colorlab.models import compensate_hellwig_2022_radial, evaluate_hellwig_2022


def test_toolchain_versions_connected() -> None:
    """Verify NumPy, colour-science, SciPy, SymPy, and pytest are all active."""
    versions = get_toolchain_versions()
    for pkg in ("numpy", "colour_science", "scipy", "sympy", "pytest"):
        assert pkg in versions and len(versions[pkg]) > 0


def test_hellwig_2022_neutral_unity_and_chromatic_hk_boost() -> None:
    """Achromatic D65 has J_HK == J (gamma == 1.0); saturated blue exhibits strong J_HK > J."""
    gray = 0.18 * D65_XYZ
    hw_gray = evaluate_hellwig_2022(gray, BRIGHT_DISPLAY_100)
    assert np.isclose(hw_gray.gamma_j_hk, 1.0, atol=1e-4)
    assert abs(float(hw_gray.delta_j_hk)) < 1e-2

    blue_xyz = scale_xyz_to_luminance(
        oklab_to_xyz(oklch_to_oklab(np.array([0.6, 0.15, 270.0]))), 0.18
    )
    hw_blue = evaluate_hellwig_2022(blue_xyz, BRIGHT_DISPLAY_100)
    assert float(hw_blue.gamma_j_hk) > 1.08
    assert float(hw_blue.J_HK) > float(hw_blue.J)


def test_hellwig_2022_radial_compensation_converges() -> None:
    """Radial Hellwig 2022 compensation matches achromatic target J_HK to < 1e-4."""
    hues = np.linspace(0.0, 360.0, 12, endpoint=False)
    oklch = np.stack([np.full_like(hues, 0.6), np.full_like(hues, 0.12), hues], axis=-1)
    xyz = scale_xyz_to_luminance(oklab_to_xyz(oklch_to_oklab(oklch)), 0.18)

    xyz_comp, j_target, j_after = compensate_hellwig_2022_radial(xyz, BRIGHT_DISPLAY_100)
    assert np.all(np.isfinite(xyz_comp))
    assert float(np.max(np.abs(j_after - j_target))) < 1e-4
    # Saturated colors must be darkened relative to neutral Y=0.18
    assert float(np.min(xyz_comp[:, 1])) < 0.16


def test_sympy_analytical_diagnostics_and_dctl_ccode() -> None:
    """Verify SymPy live derivatives match finite differences and emit valid C/DCTL code."""
    la, yt = 100.0, 0.18
    sym = compute_sympy_diagnostics(la, yt)
    assert sym.dk_br_dl_a > 0.0
    assert sym.dlstar_dy > 0.0
    assert sym.dy_comp_dgamma_at_1_2 < 0.0  # higher Gamma -> lower Y_comp

    # Verify dL*/dY against central finite difference
    eps = 1e-6
    from colorlab.core import y_to_lstar

    fd = (float(y_to_lstar(yt + eps)) - float(y_to_lstar(yt - eps))) / (2.0 * eps)
    assert np.isclose(sym.dlstar_dy, fd, rtol=1e-7)

    # Auto-generated C snippets contain standard C math tokens
    assert "pow(" in sym.dctl_snippets["k_br_c"]
    assert "cbrt(" in sym.dctl_snippets["y_comp_lstar_c"] or "pow(" in sym.dctl_snippets["y_comp_lstar_c"]


def test_scipy_nayatani_vs_hellwig_comparison_and_json_payload() -> None:
    """Verify live SciPy statistical & Fourier comparison + JSON payload serialization."""
    res = run_hk_grid_analysis(
        viewing=BRIGHT_DISPLAY_100,
        mode="object_lstar",
        gamut_strategy="chroma_compress",
    )
    cmp = compare_nayatani_vs_hellwig(res)
    assert 0.0 < cmp.rmse < 0.25
    assert cmp.pearson_r > 0.5
    assert cmp.fourier_fit_rmse < 0.05

    payload = build_toolchain_json_payload(res)
    assert "versions" in payload and "sympy" in payload and "scipy_hellwig_comparison" in payload
    assert len(payload["scipy_hellwig_comparison"]["hellwig_gamma_max_c"]) == 24
