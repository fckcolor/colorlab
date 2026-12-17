"""Explicit sRGB gamut boundary detection, reporting, and hue/Y-preserving clamping."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from colorlab.core.color_spaces import SRGB_LUMA_WEIGHTS
from colorlab.core.conversions import (
    linear_srgb_to_xyz,
    oklab_to_xyz,
    oklch_to_oklab,
    xyz_to_linear_srgb,
)
from colorlab.core.luminance import scale_xyz_to_luminance


@dataclass(frozen=True)
class GamutReport:
    """Structured out-of-gamut diagnostics for linear sRGB arrays."""

    oog_mask: np.ndarray
    negative_mask: np.ndarray
    overflow_mask: np.ndarray
    min_channel: np.ndarray
    max_channel: np.ndarray

    @property
    def total_count(self) -> int:
        return int(self.oog_mask.size)

    @property
    def oog_count(self) -> int:
        return int(np.sum(self.oog_mask))

    @property
    def negative_count(self) -> int:
        return int(np.sum(self.negative_mask))

    @property
    def overflow_count(self) -> int:
        return int(np.sum(self.overflow_mask))

    @property
    def oog_fraction(self) -> float:
        return self.oog_count / self.total_count if self.total_count else 0.0

    @property
    def worst_negative(self) -> float:
        return float(np.min(self.min_channel))

    @property
    def worst_overflow(self) -> float:
        return float(np.max(self.max_channel))

    def summary_line(self) -> str:
        return (
            f"OOG: {self.oog_count}/{self.total_count} "
            f"({self.oog_fraction * 100.0:.1f}%) | "
            f"<0: {self.negative_count} (min={self.worst_negative:.4f}) | "
            f">1: {self.overflow_count} (max={self.worst_overflow:.4f})"
        )


def analyze_srgb_gamut(
    linear_rgb: np.ndarray, tol: float = 1e-7
) -> GamutReport:
    """Detect and characterize out-of-gamut linear sRGB values without mutating them."""
    arr = np.asarray(linear_rgb, dtype=np.float64)
    min_ch = np.min(arr, axis=-1)
    max_ch = np.max(arr, axis=-1)
    neg = min_ch < -tol
    ovf = max_ch > 1.0 + tol
    oog = neg | ovf
    return GamutReport(
        oog_mask=oog,
        negative_mask=neg,
        overflow_mask=ovf,
        min_channel=min_ch,
        max_channel=max_ch,
    )


def compress_chroma_to_srgb_gamut(
    xyz: np.ndarray, tol: float = 1e-9
) -> tuple[np.ndarray, np.ndarray]:
    """Project out-of-gamut XYZ colors onto the sRGB boundary at constant Y and hue ray.

    Blends linear sRGB toward the equal-luminance achromatic point (Y, Y, Y):
        c(alpha) = g + alpha * (c - g),   g = (Y, Y, Y)
    Because the sRGB luminance weights sum to 1, physical luminance Y and the
    chromaticity direction from D65 are strictly preserved for all Y in [0, 1].

    Returns
    -------
    xyz_clamped : np.ndarray
        In-gamut CIE XYZ array.
    alpha : np.ndarray
        Per-color chroma retention factor in [0, 1] (1.0 = already in gamut).
    """
    lin = xyz_to_linear_srgb(xyz)
    Y = np.sum(lin * SRGB_LUMA_WEIGHTS, axis=-1, keepdims=True)
    # Clamp luminance to displayable [0, 1] only if strictly outside
    Y_clamped = np.clip(Y, 0.0, 1.0)
    gray = np.broadcast_to(Y_clamped, lin.shape)
    diff = lin - gray

    # Maximum alpha in [0, 1] such that 0 <= gray + alpha * diff <= 1
    with np.errstate(divide="ignore", invalid="ignore"):
        alpha_low = np.where(diff < -tol, -gray / diff, 1.0)
        alpha_high = np.where(diff > tol, (1.0 - gray) / diff, 1.0)

    alpha = np.minimum(np.min(alpha_low, axis=-1), np.min(alpha_high, axis=-1))
    alpha = np.clip(alpha, 0.0, 1.0)

    lin_clamped = gray + alpha[..., np.newaxis] * diff
    # Eliminate floating-point epsilon residuals (e.g. -1e-16)
    lin_clamped = np.clip(lin_clamped, 0.0, 1.0)
    return linear_srgb_to_xyz(lin_clamped), alpha


def max_in_gamut_chroma_oklab(
    hues_deg: np.ndarray,
    y_target: float,
    L_init: float = 0.6,
    c_upper: float = 0.40,
    n_iter: int = 44,
    exact_d65: bool = True,
) -> np.ndarray:
    """Compute exact max Oklab chroma C_max(h, Y_target) staying inside sRGB [0, 1]^3.

    Uses vectorized bisection over chroma along each hue angle, evaluating the
    actual Y-scaled XYZ -> linear sRGB transform.
    """
    hues = np.asarray(hues_deg, dtype=np.float64)
    lo = np.zeros_like(hues)
    hi = np.full_like(hues, float(c_upper))
    L_arr = np.full_like(hues, float(L_init))

    for _ in range(n_iter):
        mid = 0.5 * (lo + hi)
        oklab = oklch_to_oklab(np.stack([L_arr, mid, hues], axis=-1))
        xyz = scale_xyz_to_luminance(oklab_to_xyz(oklab, exact_d65=exact_d65), y_target)
        lin = xyz_to_linear_srgb(xyz)
        in_gamut = (np.min(lin, axis=-1) >= 0.0) & (np.max(lin, axis=-1) <= 1.0)
        lo = np.where(in_gamut, mid, lo)
        hi = np.where(in_gamut, hi, mid)

    return lo
