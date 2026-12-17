"""Gamut and luminance constraint handling for HK compensation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np

from colorlab.core.color_spaces import D65_XYZ
from colorlab.core.conversions import xyz_to_linear_srgb
from colorlab.core.gamut import (
    GamutReport,
    analyze_srgb_gamut,
    compress_chroma_to_srgb_gamut,
)

GamutStrategy = Literal["flag_only", "chroma_compress", "max_in_gamut_chroma"]


@dataclass(frozen=True)
class CompensationConstraints:
    """Explicit constraints applied during and after HK compensation.

    Attributes
    ----------
    gamut_strategy
        - "flag_only": Never silently alter XYZ; detect and report OOG patches.
        - "chroma_compress": Project OOG XYZ onto the sRGB boundary at constant
          physical luminance Y and constant chromaticity ray from D65.
        - "max_in_gamut_chroma": When generating a stimulus grid, cap each hue's
          maximum chroma to its exact in-gamut sRGB limit before compensation.
    y_min, y_max
        Allowed physical luminance bounds in [0, 1].
    """

    gamut_strategy: GamutStrategy = "flag_only"
    y_min: float = 1e-4
    y_max: float = 1.0


def apply_constraints(
    xyz: np.ndarray,
    constraints: CompensationConstraints,
) -> tuple[np.ndarray, GamutReport, np.ndarray]:
    """Enforce luminance bounds and configured gamut strategy on XYZ."""
    arr = np.asarray(xyz, dtype=np.float64).copy()
    Y = arr[..., 1]
    Y_bounded = np.clip(Y, constraints.y_min, constraints.y_max)

    # Non-positive Y (pure black or negative imaginary-primary luminance) cannot
    # be radially scaled without leaving Y=0 or sign-flipping X/Z chromaticity;
    # map those pixels cleanly to achromatic D65 at y_min.
    non_pos = Y <= 1e-15
    if np.any(non_pos):
        arr = np.where(non_pos[..., np.newaxis], constraints.y_min * D65_XYZ, arr)
        Y = arr[..., 1]
        Y_bounded = np.clip(Y, constraints.y_min, constraints.y_max)

    needs_y_clamp = np.abs(Y_bounded - Y) > 1e-12
    if np.any(needs_y_clamp):
        scale = np.where(needs_y_clamp, Y_bounded / Y, 1.0)
        arr = arr * scale[..., np.newaxis]

    lin_before = xyz_to_linear_srgb(arr)
    report = analyze_srgb_gamut(lin_before)

    if constraints.gamut_strategy == "chroma_compress":
        xyz_out, alpha = compress_chroma_to_srgb_gamut(arr)
        return xyz_out, report, alpha

    alpha = np.ones(arr.shape[:-1], dtype=np.float64)
    return arr, report, alpha
