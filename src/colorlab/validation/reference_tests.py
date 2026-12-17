"""Phase 01 & Phase 02 mathematical validation tests for EARLY ONE.

Verifies Nayatani (1997) equations, colour-science parity, exact CIE L*
inverse HK compensation, piecewise IEC 61966-2-1 sRGB OETF/EOTF, and
Oklab/CIELUV transform accuracy.
"""

from __future__ import annotations

import colour
import numpy as np
import pytest

from colorlab.calibration.display import srgb_eotf, srgb_oetf
from colorlab.calibration.viewing_conditions import (
    BRIGHT_DISPLAY_100,
    NAYATANI_REF_64,
    ViewingConditions,
)
from colorlab.compensation.optimizer import compensate_hk, run_hk_grid_analysis
from colorlab.core.color_spaces import D65_UV_PRIME, D65_XYZ, lstar_to_y, y_to_lstar
from colorlab.core.conversions import (
    linear_srgb_to_xyz,
    oklab_to_oklch,
    oklab_to_xyz,
    oklch_to_oklab,
    xy_to_uv_prime,
    xyz_to_linear_srgb,
    xyz_to_oklab,
    xyz_to_uv_prime,
)
from colorlab.core.luminance import generate_oklch_grid, scale_xyz_to_luminance
from colorlab.models.nayatani_1997 import (
    coefficient_k_br,
    gamma_luminous_nayatani1997,
    gamma_object_nayatani1997,
)


def test_k_br_normalization_and_validation() -> None:
    """K_Br is normalized to unity near 63.66 cd/m^2 and increases monotonically."""
    assert np.isclose(coefficient_k_br(63.66), 1.0001284, atol=1e-6)
    vals = coefficient_k_br(np.array([10.0, 20.0, 63.66, 100.0, 300.0]))
    assert np.all(np.diff(vals) > 0.0)
    with pytest.raises(ValueError):
        coefficient_k_br(0.0)
    with pytest.raises(ValueError):
        coefficient_k_br(-5.0)


@pytest.mark.parametrize("method", ["VCC", "VAC"])
def test_nayatani_1997_monochromatic_parity_with_colour_science(method: str) -> None:
    """Verify exact machine-precision parity with colour-science on Nayatani (1997) test wavelengths."""
    white_xy = colour.temperature.CCT_to_xy_CIE_D(6504)
    white_uv = colour.xy_to_Luv_uv(white_xy)
    wavelengths = [430, 480, 530, 580, 630]
    sample_xy = colour.XYZ_to_xy([colour.wavelength_to_XYZ(wl) for wl in wavelengths])
    sample_uv = colour.xy_to_Luv_uv(sample_xy)
    L_a = 65.0

    expected_obj = colour.HelmholtzKohlrausch_effect_object_Nayatani1997(
        sample_uv, white_uv, L_a, method=method
    )
    expected_lum = colour.HelmholtzKohlrausch_effect_luminous_Nayatani1997(
        sample_uv, white_uv, L_a, method=method
    )

    got_obj = gamma_object_nayatani1997(sample_uv, white_uv, L_a=L_a, method=method)
    got_lum = gamma_luminous_nayatani1997(sample_uv, white_uv, L_a=L_a, method=method)

    np.testing.assert_allclose(got_obj, expected_obj, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(got_lum, expected_lum, rtol=1e-12, atol=1e-12)

    if method == "VCC":
        # Published colour-science / Nayatani 1997 doctest reference targets
        np.testing.assert_allclose(
            got_obj, [2.2468383, 1.4619799, 1.1801658, 0.9031318, 1.7999376], atol=1e-5
        )
        np.testing.assert_allclose(
            got_lum, [7.4460471, 2.4767159, 1.4723422, 0.7938695, 4.1828629], atol=1e-5
        )


def test_achromatic_gray_exact_unity() -> None:
    """With D65-consistent Oklab, neutral gray (C=0) must produce Gamma_obj == 1.0 identically."""
    gray_oklab = np.array([[0.2, 0.0, 0.0], [0.6, 0.0, 0.0], [1.0, 0.0, 0.0]])
    gray_xyz = oklab_to_xyz(gray_oklab, exact_d65=True)
    np.testing.assert_allclose(gray_xyz[2], D65_XYZ, atol=1e-14)

    uv = xyz_to_uv_prime(gray_xyz)
    np.testing.assert_allclose(uv, np.broadcast_to(D65_UV_PRIME, uv.shape), atol=1e-14)

    for method in ("VCC", "VAC"):
        g_obj = gamma_object_nayatani1997(uv, D65_UV_PRIME, L_a=100.0, method=method)
        np.testing.assert_allclose(g_obj, np.ones(3), atol=1e-14)


def test_oklab_and_cieluv_conversion_accuracy() -> None:
    """Verify Oklab round-trip, raw Ottosson parity, and direct XYZ -> u'v' identity."""
    _, _, _, oklab = generate_oklch_grid(24, 8)
    xyz = oklab_to_xyz(oklab, exact_d65=True)
    oklab_rt = xyz_to_oklab(xyz, exact_d65=True)
    np.testing.assert_allclose(oklab_rt, oklab, atol=1e-12)

    # Raw Ottosson matrices match colour-science 0.4.x
    xyz_raw = oklab_to_xyz(oklab, exact_d65=False)
    xyz_cs = colour.models.Oklab_to_XYZ(oklab)
    np.testing.assert_allclose(xyz_raw, xyz_cs, atol=1e-6)

    # Direct XYZ -> u'v' matches colour.xy_to_Luv_uv(colour.XYZ_to_xy(XYZ))
    uv_direct = xyz_to_uv_prime(xyz)
    uv_cs = colour.xy_to_Luv_uv(colour.XYZ_to_xy(xyz))
    np.testing.assert_allclose(uv_direct, uv_cs, atol=1e-13)


def test_cie_lstar_roundtrip_and_object_lstar_compensation_exactness() -> None:
    """Verify object_lstar mode achieves zero equivalent-lightness residual L*_eq - L*_target."""
    Y = np.array([0.001, 0.008856, 0.05, 0.18, 0.5, 1.0])
    np.testing.assert_allclose(lstar_to_y(y_to_lstar(Y)), Y, atol=1e-14)

    for method in ("VCC", "VAC"):
        viewing = BRIGHT_DISPLAY_100.with_overrides(method=method)
        res = run_hk_grid_analysis(
            viewing=viewing, mode="object_lstar", gamut_strategy="flag_only"
        )
        # Exact zero residual on equivalent lightness L*_eq = L*(Y_comp) * Gamma_obj
        assert res.audit.max_abs_lstar_eq_residual < 1e-11
        # Radial XYZ scaling must preserve Oklab hue and u'v' identically
        assert res.audit.y_scaled_to_compensated.max_abs_dh_deg < 1e-10
        assert res.audit.y_scaled_to_compensated.max_duv < 1e-14


def test_object_lstar_vs_naive_linear_division_magnitude() -> None:
    """Demonstrate that exact CIE L* inverse produces ~3x stronger compensation than Y/Gamma_obj."""
    _, _, _, oklab = generate_oklch_grid(24, 8)
    xyz = scale_xyz_to_luminance(oklab_to_xyz(oklab, exact_d65=True), y_target=0.18)
    comp = compensate_hk(xyz, viewing=BRIGHT_DISPLAY_100, mode="object_lstar")
    naive_y = 0.18 / comp.nayatani_before.gamma_obj

    # At peak blue/magenta (Gamma_obj ~ 1.32), exact Y_comp (~0.096) is much lower than naive (~0.136)
    peak_idx = np.unravel_index(
        np.argmax(comp.nayatani_before.gamma_obj), comp.nayatani_before.gamma_obj.shape
    )
    assert comp.y_compensated[peak_idx] < 0.105
    assert naive_y[peak_idx] > 0.130
    assert (naive_y[peak_idx] - comp.y_compensated[peak_idx]) > 0.03


def test_constant_chroma_solver_preserves_oklab_chroma_and_hue() -> None:
    """Verify constant_chroma mode holds Oklab (C, h) fixed while matching L*_eq."""
    res = run_hk_grid_analysis(
        viewing=NAYATANI_REF_64,
        mode="constant_chroma",
        gamut_strategy="flag_only",
        n_hues=12,
        n_chromas=5,
    )
    assert res.audit.y_scaled_to_compensated.max_abs_dC < 1e-8
    assert res.audit.y_scaled_to_compensated.max_abs_dh_deg < 1e-6
    assert res.audit.max_abs_lstar_eq_residual < 1e-4


def test_piecewise_srgb_transfer_exact_and_distinct_from_gamma_2_2() -> None:
    """Verify exact IEC 61966-2-1 piecewise sRGB OETF/EOTF parity and linear toe behavior."""
    lin = np.array([0.0, 0.001, 0.0031308, 0.01, 0.18, 0.5, 1.0])
    enc = srgb_oetf(lin)
    enc_cs = colour.models.eotf_inverse_sRGB(lin)
    np.testing.assert_allclose(enc, enc_cs, atol=1e-12)
    np.testing.assert_allclose(srgb_eotf(enc), lin, atol=1e-14)

    # Confirm linear toe at L=0.001 differs markedly from a naive gamma-2.2 approximation
    assert np.isclose(srgb_oetf(0.001), 0.01292, atol=1e-12)
    assert abs(srgb_oetf(0.001) - (0.001 ** (1.0 / 2.2))) > 0.025


def test_srgb_matrix_parity_with_colour_science() -> None:
    """Verify explicit float64 sRGB <-> XYZ matrices match colour-science derived NPM and IEC 4-decimal table."""
    rng = np.random.default_rng(42)
    rgb = rng.uniform(0.0, 1.0, size=(32, 3))
    xyz_ours = linear_srgb_to_xyz(rgb)

    # Exact float64 match against colour-science's derived normalised primary matrix
    npm_cs = colour.normalised_primary_matrix(
        colour.RGB_COLOURSPACES["sRGB"].primaries,
        colour.RGB_COLOURSPACES["sRGB"].whitepoint,
    )
    np.testing.assert_allclose(xyz_ours, rgb @ npm_cs.T, atol=1e-14)

    # Within 1e-4 of IEC 61966-2-1 4-decimal rounded matrix used by default in colour.sRGB_to_XYZ
    xyz_cs_iec4 = colour.sRGB_to_XYZ(rgb, apply_cctf_decoding=False)
    np.testing.assert_allclose(xyz_ours, xyz_cs_iec4, atol=1e-4)
    np.testing.assert_allclose(xyz_to_linear_srgb(xyz_ours), rgb, atol=1e-14)


def test_viewing_conditions_validation() -> None:
    with pytest.raises(ValueError):
        ViewingConditions(name="bad", L_white=100.0, surround_ratio=0.2, L_a=0.0)
    with pytest.raises(ValueError):
        ViewingConditions(name="bad", L_white=100.0, surround_ratio=0.2, L_a=50.0, method="INVALID")  # type: ignore[arg-type]
