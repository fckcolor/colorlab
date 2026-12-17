"""Exact IEC 61966-2-1 sRGB transfer functions and display encoding."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np

from colorlab.core.conversions import linear_srgb_to_xyz, xyz_to_linear_srgb
from colorlab.core.gamut import (
    GamutReport,
    analyze_srgb_gamut,
    compress_chroma_to_srgb_gamut,
)

# Exact IEC 61966-2-1 piecewise sRGB transfer constants
SRGB_LINEAR_THRESHOLD: float = 0.0031308
SRGB_ENCODED_THRESHOLD: float = 12.92 * SRGB_LINEAR_THRESHOLD  # 0.040449936
SRGB_ALPHA: float = 0.055
SRGB_GAMMA: float = 2.4

DisplayGamutPolicy = Literal["flag_only", "chroma_compress"]


def srgb_oetf(linear_rgb: np.ndarray) -> np.ndarray:
    """Exact IEC 61966-2-1 piecewise sRGB encoding transfer function (linear -> sRGB).

    Unlike a gamma-2.2 power-law approximation, preserves the linear toe slope
    (12.92 * L for L <= 0.0031308) and exact 1/2.4 power segment.
    """
    L = np.asarray(linear_rgb, dtype=np.float64)
    sign = np.sign(L)
    abs_L = np.abs(L)
    encoded = np.where(
        abs_L <= SRGB_LINEAR_THRESHOLD,
        12.92 * abs_L,
        (1.0 + SRGB_ALPHA) * np.power(np.maximum(abs_L, 0.0), 1.0 / SRGB_GAMMA)
        - SRGB_ALPHA,
    )
    return sign * encoded


def srgb_eotf(encoded_rgb: np.ndarray) -> np.ndarray:
    """Exact IEC 61966-2-1 piecewise sRGB decoding transfer function (sRGB -> linear)."""
    V = np.asarray(encoded_rgb, dtype=np.float64)
    sign = np.sign(V)
    abs_V = np.abs(V)
    linear = np.where(
        abs_V <= SRGB_ENCODED_THRESHOLD,
        abs_V / 12.92,
        np.power((abs_V + SRGB_ALPHA) / (1.0 + SRGB_ALPHA), SRGB_GAMMA),
    )
    return sign * linear


@dataclass(frozen=True)
class DisplayEncodingResult:
    """Output of XYZ -> sRGB display encoding with explicit gamut diagnostics."""

    srgb_encoded: np.ndarray
    linear_rgb_raw: np.ndarray
    linear_rgb_display: np.ndarray
    xyz_display: np.ndarray
    gamut_report: GamutReport
    chroma_retention: np.ndarray


def encode_xyz_for_srgb_display(
    xyz: np.ndarray,
    gamut_policy: DisplayGamutPolicy = "flag_only",
) -> DisplayEncodingResult:
    """Convert CIE XYZ to display-ready IEC 61966-2-1 sRGB without silent clipping.

    Parameters
    ----------
    xyz
        Input CIE XYZ tristimulus array.
    gamut_policy
        - "flag_only": Report OOG patches explicitly; clip only the final
          display buffer for rendering while recording exact xyz_display shift.
        - "chroma_compress": Apply Y- and hue-preserving radial chroma
          compression onto the sRGB boundary prior to OETF encoding.
    """
    lin_raw = xyz_to_linear_srgb(xyz)
    report = analyze_srgb_gamut(lin_raw)

    if gamut_policy == "chroma_compress":
        xyz_in_gamut, alpha = compress_chroma_to_srgb_gamut(xyz)
        lin_disp = np.clip(xyz_to_linear_srgb(xyz_in_gamut), 0.0, 1.0)
    elif gamut_policy == "flag_only":
        alpha = np.ones(lin_raw.shape[:-1], dtype=np.float64)
        lin_disp = np.clip(lin_raw, 0.0, 1.0)
    else:
        raise ValueError(f"Unknown gamut_policy: {gamut_policy!r}")

    srgb_enc = srgb_oetf(lin_disp)
    xyz_disp = linear_srgb_to_xyz(lin_disp)
    return DisplayEncodingResult(
        srgb_encoded=srgb_enc,
        linear_rgb_raw=lin_raw,
        linear_rgb_display=lin_disp,
        xyz_display=xyz_disp,
        gamut_report=report,
        chroma_retention=alpha,
    )
