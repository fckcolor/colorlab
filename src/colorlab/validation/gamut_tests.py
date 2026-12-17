"""Phase 02 gamut detection, boundary compression, and shift-audit tests."""

from __future__ import annotations

import numpy as np
import pytest

from colorlab.calibration.display import encode_xyz_for_srgb_display
from colorlab.calibration.viewing_conditions import BRIGHT_DISPLAY_100
from colorlab.compensation.optimizer import run_hk_grid_analysis
from colorlab.core.conversions import xyz_to_linear_srgb, xyz_to_uv_prime
from colorlab.core.gamut import (
    analyze_srgb_gamut,
    compress_chroma_to_srgb_gamut,
    max_in_gamut_chroma_oklab,
)
from colorlab.core.luminance import angular_diff_deg


def test_raw_grid_explicitly_detects_out_of_gamut_patches() -> None:
    """Raw 24x8 c in [0, 0.15] grid has OOG patches; flag_only reports them explicitly."""
    res = run_hk_grid_analysis(
        viewing=BRIGHT_DISPLAY_100,
        mode="object_lstar",
        gamut_strategy="flag_only",
    )
    report = res.display_orig.gamut_report
    assert report.total_count == 24 * 8
    assert report.oog_count > 0
    assert report.negative_count == report.oog_count
    assert report.worst_negative < -0.05
    # Verify silent display clipping under flag_only introduces measurable Y and hue distortion
    assert res.audit.y_scaled_to_display_orig.max_abs_dY > 0.01
    assert res.audit.y_scaled_to_display_orig.max_abs_dh_deg > 5.0


def test_chroma_compress_eliminates_oog_and_preserves_y_and_hue_ray() -> None:
    """Radial linear-sRGB chroma compression preserves physical Y and CIE u'v' hue direction."""
    res_raw = run_hk_grid_analysis(
        viewing=BRIGHT_DISPLAY_100,
        mode="object_lstar",
        gamut_strategy="flag_only",
    )
    xyz_in = res_raw.xyz_y_scaled
    xyz_clamped, alpha = compress_chroma_to_srgb_gamut(xyz_in)

    # Strictly in-gamut after compression
    lin_after = xyz_to_linear_srgb(xyz_clamped)
    assert analyze_srgb_gamut(lin_after, tol=1e-9).oog_count == 0
    assert np.all((alpha >= 0.0) & (alpha <= 1.0))

    # Physical luminance Y strictly preserved
    np.testing.assert_allclose(xyz_clamped[..., 1], xyz_in[..., 1], atol=1e-12)

    # Chromaticity hue angle relative to D65 strictly preserved for all chromatic patches
    w_uv = BRIGHT_DISPLAY_100.white_uv_prime
    uv_before = xyz_to_uv_prime(xyz_in)
    uv_after = xyz_to_uv_prime(xyz_clamped)
    h_before = np.degrees(np.arctan2(uv_before[..., 1] - w_uv[1], uv_before[..., 0] - w_uv[0]))
    h_after = np.degrees(np.arctan2(uv_after[..., 1] - w_uv[1], uv_after[..., 0] - w_uv[0]))
    chromatic = res_raw.chroma_matrix > 1e-6
    max_angle_err = np.max(np.abs(angular_diff_deg(h_after[chromatic], h_before[chromatic])))
    assert max_angle_err < 1e-7


@pytest.mark.parametrize("mode", ["object_lstar", "luminous_ratio"])
def test_max_in_gamut_chroma_grid_has_zero_oog_and_zero_display_shift(mode: str) -> None:
    """Capping chroma per hue to C_max(h, Y=0.18) eliminates all OOG clipping before and after HK."""
    res = run_hk_grid_analysis(
        viewing=BRIGHT_DISPLAY_100,
        mode=mode,
        gamut_strategy="max_in_gamut_chroma",
    )
    assert res.display_orig.gamut_report.oog_count == 0
    assert res.display_comp.gamut_report.oog_count == 0
    assert res.audit.y_scaled_to_display_orig.max_abs_dY < 1e-12
    assert res.audit.y_scaled_to_display_orig.max_abs_dh_deg < 1e-10
    assert res.audit.compensated_to_display_comp.max_abs_dY < 1e-12
    assert res.audit.compensated_to_display_comp.max_abs_dh_deg < 1e-10


def test_chroma_compress_end_to_end_zero_display_oog() -> None:
    """End-to-end pipeline with chroma_compress produces zero OOG display patches."""
    res = run_hk_grid_analysis(
        viewing=BRIGHT_DISPLAY_100,
        mode="object_lstar",
        gamut_strategy="chroma_compress",
    )
    assert analyze_srgb_gamut(res.display_orig.linear_rgb_display).oog_count == 0
    assert analyze_srgb_gamut(res.display_comp.linear_rgb_display).oog_count == 0
    assert res.audit.max_abs_lstar_eq_residual < 1e-11


def test_max_in_gamut_chroma_monotonic_boundary() -> None:
    """Verify max_in_gamut_chroma_oklab returns strictly positive feasible chroma for all hues."""
    hues = np.linspace(0.0, 360.0, 36, endpoint=False)
    c_max = max_in_gamut_chroma_oklab(hues, y_target=0.18)
    assert np.all(c_max > 0.08)
    assert np.all(c_max < 0.35)


def test_display_encoder_rejects_unknown_policy() -> None:
    xyz = np.array([0.18, 0.18, 0.18])
    with pytest.raises(ValueError):
        encode_xyz_for_srgb_display(xyz, gamut_policy="silent_clip")  # type: ignore[arg-type]
