"""Vectorized color space conversions for EARLY ONE.

Supports arbitrary leading batch dimensions (e.g., (3,), (N, 3), (H, C, 3)).
"""

from __future__ import annotations

import numpy as np

from colorlab.core.color_spaces import (
    D65_UV_PRIME,
    MATRIX_OKLAB_M1_D65,
    MATRIX_OKLAB_M1_D65_INV,
    MATRIX_OKLAB_M1_RAW,
    MATRIX_OKLAB_M1_RAW_INV,
    MATRIX_OKLAB_M2_D65,
    MATRIX_OKLAB_M2_D65_INV,
    MATRIX_OKLAB_M2_RAW,
    MATRIX_OKLAB_M2_RAW_INV,
    MATRIX_SRGB_TO_XYZ,
    MATRIX_XYZ_TO_SRGB,
    y_to_lstar,
)


def _signed_cbrt(x: np.ndarray) -> np.ndarray:
    """Real cube root preserving sign for negative out-of-gamut cone values."""
    return np.cbrt(x)


def oklch_to_oklab(oklch: np.ndarray) -> np.ndarray:
    """Convert Oklch (L, C, h_deg) to Oklab (L, a, b)."""
    arr = np.asarray(oklch, dtype=np.float64)
    L = arr[..., 0]
    C = arr[..., 1]
    h_rad = np.radians(arr[..., 2])
    a = C * np.cos(h_rad)
    b = C * np.sin(h_rad)
    return np.stack([L, a, b], axis=-1)


def oklab_to_oklch(oklab: np.ndarray) -> np.ndarray:
    """Convert Oklab (L, a, b) to Oklch (L, C, h_deg in [0, 360))."""
    arr = np.asarray(oklab, dtype=np.float64)
    L = arr[..., 0]
    a = arr[..., 1]
    b = arr[..., 2]
    C = np.hypot(a, b)
    h_deg = np.degrees(np.arctan2(b, a)) % 360.0
    return np.stack([L, C, h_deg], axis=-1)


def oklab_to_xyz(oklab: np.ndarray, exact_d65: bool = True) -> np.ndarray:
    """Convert Oklab (L, a, b) to CIE XYZ.

    Parameters
    ----------
    oklab
        Array with last dimension 3 containing (L, a, b).
    exact_d65
        If True (default), uses D65-normalized Oklab matrices so [1, 0, 0]
        maps exactly to CIE D65 XYZ. If False, uses raw Ottosson (2020)
        matrices matching colour-science 0.4.x.
    """
    arr = np.asarray(oklab, dtype=np.float64)
    m2_inv = MATRIX_OKLAB_M2_D65_INV if exact_d65 else MATRIX_OKLAB_M2_RAW_INV
    m1_inv = MATRIX_OKLAB_M1_D65_INV if exact_d65 else MATRIX_OKLAB_M1_RAW_INV
    lms_cbrt = arr @ m2_inv.T
    lms = lms_cbrt**3
    return lms @ m1_inv.T


def xyz_to_oklab(xyz: np.ndarray, exact_d65: bool = True) -> np.ndarray:
    """Convert CIE XYZ to Oklab (L, a, b)."""
    arr = np.asarray(xyz, dtype=np.float64)
    m1 = MATRIX_OKLAB_M1_D65 if exact_d65 else MATRIX_OKLAB_M1_RAW
    m2 = MATRIX_OKLAB_M2_D65 if exact_d65 else MATRIX_OKLAB_M2_RAW
    lms = arr @ m1.T
    lms_cbrt = _signed_cbrt(lms)
    return lms_cbrt @ m2.T


def xyz_to_xy(xyz: np.ndarray) -> np.ndarray:
    """Convert CIE XYZ to CIE 1931 (x, y) chromaticity coordinates."""
    arr = np.asarray(xyz, dtype=np.float64)
    s = arr[..., 0] + arr[..., 1] + arr[..., 2]
    safe_s = np.where(np.abs(s) > 1e-15, s, 1.0)
    x = np.where(np.abs(s) > 1e-15, arr[..., 0] / safe_s, 0.0)
    y = np.where(np.abs(s) > 1e-15, arr[..., 1] / safe_s, 0.0)
    return np.stack([x, y], axis=-1)


def xy_to_uv_prime(xy: np.ndarray) -> np.ndarray:
    """Convert CIE 1931 (x, y) to CIE 1976 UCS (u', v') chromaticity."""
    arr = np.asarray(xy, dtype=np.float64)
    x = arr[..., 0]
    y = arr[..., 1]
    denom = -2.0 * x + 12.0 * y + 3.0
    safe_d = np.where(np.abs(denom) > 1e-15, denom, 1.0)
    u_p = np.where(np.abs(denom) > 1e-15, (4.0 * x) / safe_d, 0.0)
    v_p = np.where(np.abs(denom) > 1e-15, (9.0 * y) / safe_d, 0.0)
    return np.stack([u_p, v_p], axis=-1)


def xyz_to_uv_prime(
    xyz: np.ndarray,
    black_uv_prime: np.ndarray = D65_UV_PRIME,
) -> np.ndarray:
    """Convert CIE XYZ directly to CIE 1976 UCS (u', v') chromaticity.

    Uses the direct algebraic identity u' = 4X / (X + 15Y + 3Z),
    v' = 9Y / (X + 15Y + 3Z), avoiding intermediate (x, y) normalization.
    Degenerate/black tristimulus values (denom <= 1e-15 or Y <= 0) fall back
    to `black_uv_prime` (default D65) so achromatic black never yields bogus
    non-zero saturation s_uv.
    """
    arr = np.asarray(xyz, dtype=np.float64)
    X, Y, Z = arr[..., 0], arr[..., 1], arr[..., 2]
    denom = X + 15.0 * Y + 3.0 * Z
    valid = (denom > 1e-15) & (Y > 0.0)
    safe_d = np.where(valid, denom, 1.0)
    u_p = np.where(valid, (4.0 * X) / safe_d, float(black_uv_prime[0]))
    v_p = np.where(valid, (9.0 * Y) / safe_d, float(black_uv_prime[1]))
    return np.stack([u_p, v_p], axis=-1)


def xyz_to_cieluv(
    xyz: np.ndarray,
    white_uv_prime: np.ndarray = D65_UV_PRIME,
    y_n: float = 1.0,
) -> dict[str, np.ndarray]:
    """Compute CIELUV coordinates (L*, u*, v*), chroma C*_uv, saturation s_uv, and hue."""
    arr = np.asarray(xyz, dtype=np.float64)
    Lstar = y_to_lstar(arr[..., 1], y_n=y_n)
    uv = xyz_to_uv_prime(arr, black_uv_prime=white_uv_prime)
    du = uv[..., 0] - white_uv_prime[0]
    dv = uv[..., 1] - white_uv_prime[1]
    u_star = 13.0 * Lstar * du
    v_star = 13.0 * Lstar * dv
    s_uv = 13.0 * np.hypot(du, dv)
    C_uv = np.hypot(u_star, v_star)
    h_uv_deg = np.degrees(np.arctan2(dv, du)) % 360.0
    return {
        "Lstar": Lstar,
        "u_star": u_star,
        "v_star": v_star,
        "uv_prime": uv,
        "s_uv": s_uv,
        "C_uv": C_uv,
        "h_uv_deg": h_uv_deg,
    }


def xyz_to_linear_srgb(xyz: np.ndarray) -> np.ndarray:
    """Convert CIE XYZ (D65) to linear IEC 61966-2-1 sRGB (unclipped)."""
    arr = np.asarray(xyz, dtype=np.float64)
    return arr @ MATRIX_XYZ_TO_SRGB.T


def linear_srgb_to_xyz(linear_rgb: np.ndarray) -> np.ndarray:
    """Convert linear IEC 61966-2-1 sRGB to CIE XYZ (D65)."""
    arr = np.asarray(linear_rgb, dtype=np.float64)
    return arr @ MATRIX_SRGB_TO_XYZ.T
