"""Color space constants, reference whites, and transformation matrices.

All matrices are defined in double precision (float64) and aligned to the
CIE 1931 2-degree standard observer D65 white point so that achromatic colors
map cleanly with zero residual chromaticity across Oklab, CIELUV, CIE L*,
and IEC 61966-2-1 sRGB.
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# CIE 1931 2-degree Standard Observer — D65 (IEC 61966-2-1)
# ---------------------------------------------------------------------------
D65_XY: np.ndarray = np.array([0.3127, 0.3290], dtype=np.float64)
D65_XYZ: np.ndarray = np.array(
    [
        D65_XY[0] / D65_XY[1],
        1.0,
        (1.0 - D65_XY[0] - D65_XY[1]) / D65_XY[1],
    ],
    dtype=np.float64,
)
D65_UV_PRIME: np.ndarray = np.array(
    [
        (4.0 * D65_XY[0]) / (-2.0 * D65_XY[0] + 12.0 * D65_XY[1] + 3.0),
        (9.0 * D65_XY[1]) / (-2.0 * D65_XY[0] + 12.0 * D65_XY[1] + 3.0),
    ],
    dtype=np.float64,
)

# ---------------------------------------------------------------------------
# Standard RGB Primaries (sRGB, Display P3, Rec.2020) & Exact Float64 Matrices
# ---------------------------------------------------------------------------
SRGB_PRIMARIES_XY: np.ndarray = np.array(
    [
        [0.6400, 0.3300],  # Red
        [0.3000, 0.6000],  # Green
        [0.1500, 0.0600],  # Blue
    ],
    dtype=np.float64,
)
P3_PRIMARIES_XY: np.ndarray = np.array(
    [
        [0.6800, 0.3200],  # Red
        [0.2650, 0.6900],  # Green
        [0.1500, 0.0600],  # Blue
    ],
    dtype=np.float64,
)
REC2020_PRIMARIES_XY: np.ndarray = np.array(
    [
        [0.7080, 0.2920],  # Red
        [0.1700, 0.7970],  # Green
        [0.1310, 0.0460],  # Blue
    ],
    dtype=np.float64,
)
RGB_PRIMARIES_XY: dict[str, np.ndarray] = {
    "sRGB": SRGB_PRIMARIES_XY,
    "P3": P3_PRIMARIES_XY,
    "Rec2020": REC2020_PRIMARIES_XY,
}


def _build_rgb_to_xyz_matrix(
    primaries_xy: np.ndarray, white_xyz: np.ndarray
) -> np.ndarray:
    """Derive exact 3x3 linear RGB -> CIE XYZ matrix from chromaticities."""
    x = primaries_xy[:, 0]
    y = primaries_xy[:, 1]
    z = 1.0 - x - y
    M_prim = np.vstack([x / y, np.ones_like(y), z / y])
    S = np.linalg.solve(M_prim, white_xyz)
    return M_prim * S[np.newaxis, :]


MATRIX_SRGB_TO_XYZ: np.ndarray = _build_rgb_to_xyz_matrix(
    SRGB_PRIMARIES_XY, D65_XYZ
)
MATRIX_XYZ_TO_SRGB: np.ndarray = np.linalg.inv(MATRIX_SRGB_TO_XYZ)
MATRIX_P3_TO_XYZ: np.ndarray = _build_rgb_to_xyz_matrix(P3_PRIMARIES_XY, D65_XYZ)
MATRIX_XYZ_TO_P3: np.ndarray = np.linalg.inv(MATRIX_P3_TO_XYZ)
MATRIX_REC2020_TO_XYZ: np.ndarray = _build_rgb_to_xyz_matrix(
    REC2020_PRIMARIES_XY, D65_XYZ
)
MATRIX_XYZ_TO_REC2020: np.ndarray = np.linalg.inv(MATRIX_REC2020_TO_XYZ)
SRGB_LUMA_WEIGHTS: np.ndarray = MATRIX_SRGB_TO_XYZ[1].copy()

# ---------------------------------------------------------------------------
# Oklab matrices (Ottosson 2020 + D65-exact white-normalized variant)
# ---------------------------------------------------------------------------
# Raw Ottosson (2020) published matrices (matches colour-science 0.4.x).
# Note: Raw M1 maps Oklab [1, 0, 0] to XYZ = [0.95047, 1.00000, 1.08830],
# which differs slightly in Z from CIE D65 (1.08906), causing a small
# non-zero chromaticity residual (~6e-5 in u'v') on achromatic gray.
MATRIX_OKLAB_M1_RAW: np.ndarray = np.array(
    [
        [0.8189330101, 0.3618667424, -0.1288597137],
        [0.0329845436, 0.9293118715, 0.0361456387],
        [0.0482003018, 0.2643662691, 0.6338517070],
    ],
    dtype=np.float64,
)
MATRIX_OKLAB_M2_RAW: np.ndarray = np.array(
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ],
    dtype=np.float64,
)
MATRIX_OKLAB_M1_RAW_INV: np.ndarray = np.linalg.inv(MATRIX_OKLAB_M1_RAW)
MATRIX_OKLAB_M2_RAW_INV: np.ndarray = np.linalg.inv(MATRIX_OKLAB_M2_RAW)

# D65-exact variant: normalize rows of M1 so M1 @ D65_XYZ == [1, 1, 1],
# and enforce exact M2 @ [1, 1, 1] == [1, 0, 0] (< 4e-8 adjustment on M2).
_m1_white_response = MATRIX_OKLAB_M1_RAW @ D65_XYZ
MATRIX_OKLAB_M1_D65: np.ndarray = (
    MATRIX_OKLAB_M1_RAW / _m1_white_response[:, np.newaxis]
)
MATRIX_OKLAB_M2_D65: np.ndarray = MATRIX_OKLAB_M2_RAW.copy()
MATRIX_OKLAB_M2_D65[0] /= MATRIX_OKLAB_M2_D65[0].sum()
MATRIX_OKLAB_M2_D65[1, 2] = -(MATRIX_OKLAB_M2_D65[1, 0] + MATRIX_OKLAB_M2_D65[1, 1])
MATRIX_OKLAB_M2_D65[2, 2] = -(MATRIX_OKLAB_M2_D65[2, 0] + MATRIX_OKLAB_M2_D65[2, 1])
MATRIX_OKLAB_M1_D65_INV: np.ndarray = np.linalg.inv(MATRIX_OKLAB_M1_D65)
MATRIX_OKLAB_M2_D65_INV: np.ndarray = np.linalg.inv(MATRIX_OKLAB_M2_D65)

# ---------------------------------------------------------------------------
# CIE L* exact rational constants (CIE 1976)
# ---------------------------------------------------------------------------
CIE_E: float = (6.0 / 29.0) ** 3  # 216 / 24389 ≈ 0.008856451679
CIE_K: float = (29.0 / 3.0) ** 3  # 24389 / 27 ≈ 903.2962962963


def y_to_lstar(y: np.ndarray | float, y_n: float = 1.0) -> np.ndarray:
    """Convert relative luminance Y to CIE 1976 lightness L* >= 0 (non-negative safe)."""
    yr = np.maximum(np.asarray(y, dtype=np.float64) / float(y_n), 0.0)
    return np.where(
        yr > CIE_E,
        116.0 * np.cbrt(yr) - 16.0,
        CIE_K * yr,
    )


def lstar_to_y(lstar: np.ndarray | float, y_n: float = 1.0) -> np.ndarray:
    """Invert CIE 1976 lightness L* >= 0 to relative luminance Y >= 0 (non-negative safe)."""
    ls = np.maximum(np.asarray(lstar, dtype=np.float64), 0.0)
    f = (ls + 16.0) / 116.0
    yr = np.where(ls > 8.0, f**3, ls / CIE_K)
    return yr * float(y_n)
