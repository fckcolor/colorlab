"""Validation tests for cursor-driven live sampling, hue strips, and motion throttling."""

from __future__ import annotations

import numpy as np

from colorlab.calibration.viewing_conditions import BRIGHT_DISPLAY_100
from colorlab.core.color_spaces import D65_UV_PRIME
from colorlab.interface import (
    MotionThrottle,
    evaluate_hue_strip,
    sample_oklch_point,
    sample_srgb_pixel,
    sample_uv_prime_point,
)


def test_sample_oklch_continuous_neutral_and_chromatic() -> None:
    """Continuous cursor sampling yields exact Gamma_obj == 1.0 at C=0 and exact L*_eq for chromatic hues."""
    s_gray = sample_oklch_point(
        123.4, 0.0, viewing=BRIGHT_DISPLAY_100, mode="object_lstar", y_target=0.18
    )
    assert np.isclose(s_gray.gamma_obj, 1.0, atol=1e-12)
    assert np.isclose(s_gray.y_comp, 0.18, atol=1e-12)
    assert not s_gray.is_oog_orig

    # Arbitrary non-grid hue & chroma (continuous cursor coordinate)
    s_blue = sample_oklch_point(
        273.5, 0.137, viewing=BRIGHT_DISPLAY_100, mode="object_lstar", y_target=0.18
    )
    assert s_blue.gamma_obj > 1.2
    assert s_blue.y_comp < 0.12
    assert abs(s_blue.lstar_eq_after - s_blue.lstar_orig) < 1e-10
    assert s_blue.hex_orig.startswith("#") and len(s_blue.hex_orig) == 7
    assert s_blue.hex_orig != s_blue.hex_comp


def test_sample_uv_prime_cursor_d65_and_out_of_gamut() -> None:
    """Hovering D65 in (u', v') yields neutral gray; outside sRGB triangle flags OOG."""
    s_d65 = sample_uv_prime_point(
        float(D65_UV_PRIME[0]),
        float(D65_UV_PRIME[1]),
        viewing=BRIGHT_DISPLAY_100,
        y_target=0.18,
    )
    assert np.isclose(s_d65.gamma_obj, 1.0, atol=1e-11)
    assert not s_d65.is_oog_orig

    # Far cyan outside sRGB triangle
    s_oog = sample_uv_prime_point(
        0.06, 0.45, viewing=BRIGHT_DISPLAY_100, gamut_strategy="flag_only", y_target=0.18
    )
    assert s_oog.is_oog_orig


def test_sample_srgb_pixel_roundtrip_and_compensation() -> None:
    """Global screen eyedropper pixel sampler handles neutral, saturated, and near-black pixels."""
    s_gray = sample_srgb_pixel((0.5, 0.5, 0.5), viewing=BRIGHT_DISPLAY_100, screen_xy=(420, 310))
    assert np.isclose(s_gray.gamma_obj, 1.0, atol=1e-12)
    assert s_gray.source == "screen_pixel"
    assert s_gray.cursor_x == 420.0 and s_gray.cursor_y == 310.0

    s_blue = sample_srgb_pixel((0.15, 0.25, 0.90), viewing=BRIGHT_DISPLAY_100)
    assert s_blue.gamma_obj > 1.25
    assert s_blue.y_comp < s_blue.y_orig

    # Pure black guard (no NaN / ZeroDivisionError)
    s_black = sample_srgb_pixel((0.0, 0.0, 0.0), viewing=BRIGHT_DISPLAY_100)
    assert np.isfinite(s_black.gamma_obj) and np.isfinite(s_black.y_comp)


def test_evaluate_hue_strip_vectorized_shape_and_bounds() -> None:
    """Continuous hue strip evaluates smoothly for any hovered hue angle."""
    chromas, s_orig, s_comp, g_obj, oog = evaluate_hue_strip(
        268.4,
        chroma_max=0.15,
        n_steps=32,
        viewing=BRIGHT_DISPLAY_100,
        mode="object_lstar",
        gamut_strategy="max_in_gamut_chroma",
    )
    assert chromas.shape == (32,)
    assert s_orig.shape == (32, 3)
    assert s_comp.shape == (32, 3)
    assert g_obj.shape == (32,)
    assert np.all(oog == False)  # noqa: E712
    assert np.isclose(g_obj[0], 1.0, atol=1e-12)
    assert g_obj[-1] > g_obj[0]


def test_motion_throttle_coalesces_bursts_and_delivers_final_position() -> None:
    """MotionThrottle fires leading edge immediately and coalesces burst to final cursor coord."""
    fired: list[tuple[float, float]] = []
    scheduled: list[tuple[int, object]] = []

    def fake_schedule(delay_ms: int, fn):
        scheduled.append((delay_ms, fn))
        return len(scheduled)

    def fake_cancel(_token) -> None:
        pass

    throttle = MotionThrottle(
        schedule_fn=fake_schedule,
        cancel_fn=fake_cancel,
        callback=lambda payload: fired.append(payload),
        interval_ms=50,
    )

    # First event fires immediately (leading edge)
    throttle.submit((10.0, 20.0))
    assert fired == [(10.0, 20.0)]

    # Rapid burst within 50ms coalesces into a single scheduled trailing flush
    throttle.submit((11.0, 21.0))
    throttle.submit((12.0, 22.0))
    throttle.submit((99.0, 88.0))
    assert len(fired) == 1
    assert len(scheduled) == 1

    # Executing the trailing callback delivers ONLY the final resting coordinate
    _, flush_fn = scheduled[0]
    flush_fn()
    assert fired == [(10.0, 20.0), (99.0, 88.0)]


def test_gui_warning_panel_diagnostics_and_quick_fixes() -> None:
    """Verify Chromance Studio structured warnings report sRGB OOG & legacy mode with quick-fixes."""
    from colorlab import studio as gui

    # Default flag_only emits actionable SRGB_OOG warning
    s_warn = gui.compute_validated_state(100.0, 0.18, 0.18, "VCC", "object_lstar", "flag_only")
    assert s_warn["overall"] == "WARN"
    codes = [w["code"] for w in s_warn["warnings"]]
    assert "SRGB_OOG" in codes
    assert any(f.get("gamut") == "chroma_compress" for f in s_warn["warnings"][0]["fixes"])

    # Applying chroma_compress clears all warnings -> PASS (8/8)
    s_pass = gui.compute_validated_state(100.0, 0.18, 0.18, "VCC", "object_lstar", "chroma_compress")
    assert s_pass["overall"] == "PASS"
    assert s_pass["warnings"] == []

    # Legacy linear emits LEGACY_LINEAR_UNDERCOMP warning with object_lstar quick-fix
    s_leg = gui.compute_validated_state(100.0, 0.18, 0.18, "VCC", "legacy_linear", "chroma_compress")
    assert any(w["code"] == "LEGACY_LINEAR_UNDERCOMP" for w in s_leg["warnings"])

