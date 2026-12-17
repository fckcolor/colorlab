"""Hellwig and Fairchild (2022) CAM16 + Helmholtz-Kohlrausch (HK) model wrapper.

Reference:
    Hellwig, L., & Fairchild, M. D. (2022). Brightness, lightness,
    colorfulness, and chroma in CIECAM02 and CAM16. Color Research &
    Application, 47(5), 1083-1095.
    Hellwig, L., Stolitzka, D., & Fairchild, M. D. (2022). Extending CIECAM02
    and CAM16 for the Helmholtz-Kohlrausch effect. Color Research &
    Application, 47(5), 1096-1104.
"""

from __future__ import annotations

from dataclasses import dataclass
import colour
import numpy as np

from colorlab.calibration.viewing_conditions import ViewingConditions
from colorlab.core.color_spaces import D65_XYZ


@dataclass(frozen=True)
class Hellwig2022Result:
    """Hellwig & Fairchild (2022) appearance correlates and HK lightness ratio."""

    J: np.ndarray
    J_HK: np.ndarray
    Q: np.ndarray
    Q_HK: np.ndarray
    C: np.ndarray
    M: np.ndarray
    h_deg: np.ndarray
    gamma_j_hk: np.ndarray  # Effective HK lightness multiplier: J_HK / J
    delta_j_hk: np.ndarray  # Additive HK lightness boost: J_HK - J


def _white_xyz_from_viewing(viewing: ViewingConditions) -> np.ndarray:
    """Derive unit-luminance reference white CIE XYZ from viewing.white_xy."""
    xy = np.asarray(viewing.white_xy, dtype=np.float64)
    wx, wy = float(xy[0]), float(xy[1])
    if not (np.isfinite(wx) and np.isfinite(wy) and wy > 1e-9):
        return D65_XYZ.copy()
    return np.array([wx / wy, 1.0, (1.0 - wx - wy) / wy], dtype=np.float64)


def evaluate_hellwig_2022(
    xyz: np.ndarray,
    viewing: ViewingConditions,
    y_b: float | None = None,
    discount_illuminant: bool = True,
) -> Hellwig2022Result:
    """Evaluate Hellwig & Fairchild (2022) with HK extension on unit-scale CIE XYZ.

    Parameters
    ----------
    xyz
        CIE XYZ tristimulus array on [0, 1] scale (Y_white = 1.0).
    viewing
        Photometric viewing conditions (uses ``L_a``, ``white_xy``, and ``surround_ratio``).
    y_b
        Background relative luminance factor in [0, 100] (defaults to ``viewing.surround_ratio * 100``).
    discount_illuminant
        If True (default), assumes complete adaptation (D = 1.0) so
        achromatic gray yields C = 0 and J_HK / J = 1.0 (apples-to-apples with
        Nayatani 1997). Set False to model partial adaptation.
    """
    arr = np.asarray(xyz, dtype=np.float64)
    orig_shape = arr.shape[:-1]
    xyz_100 = np.maximum(arr.reshape(-1, 3), 0.0) * 100.0
    xyz_w_100 = _white_xyz_from_viewing(viewing) * 100.0
    eff_yb = float(viewing.surround_ratio * 100.0) if y_b is None else float(y_b)

    spec = colour.XYZ_to_Hellwig2022(
        xyz_100,
        xyz_w_100,
        L_A=float(viewing.L_a),
        Y_b=eff_yb,
        discount_illuminant=discount_illuminant,
        compute_H=False,
    )

    J = np.asarray(spec.J, dtype=np.float64).reshape(orig_shape)
    J_HK = np.asarray(spec.J_HK, dtype=np.float64).reshape(orig_shape)
    Q = np.asarray(spec.Q, dtype=np.float64).reshape(orig_shape)
    Q_HK = np.asarray(spec.Q_HK, dtype=np.float64).reshape(orig_shape)
    C = np.asarray(spec.C, dtype=np.float64).reshape(orig_shape)
    M = np.asarray(spec.M, dtype=np.float64).reshape(orig_shape)
    h = np.asarray(spec.h, dtype=np.float64).reshape(orig_shape)

    safe_J = np.where(np.abs(J) > 1e-9, J, 1.0)
    gamma_j_hk = np.where(np.abs(J) > 1e-9, J_HK / safe_J, 1.0)
    delta_j_hk = J_HK - J

    return Hellwig2022Result(
        J=J,
        J_HK=J_HK,
        Q=Q,
        Q_HK=Q_HK,
        C=C,
        M=M,
        h_deg=h,
        gamma_j_hk=gamma_j_hk,
        delta_j_hk=delta_j_hk,
    )


def compensate_hellwig_2022_radial(
    xyz: np.ndarray,
    viewing: ViewingConditions,
    y_b: float | None = None,
    n_iter: int = 24,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Scale XYZ radially so Hellwig 2022 J_HK matches an achromatic reference of the same Y.

    Uses vectorized bisection over radial luminance scale k in [0.15, 1.50] so
    chromaticity (u', v') and Oklab hue are strictly preserved.

    Returns
    -------
    xyz_comp : np.ndarray
        HK-compensated CIE XYZ.
    j_hk_target : np.ndarray
        Target achromatic J_HK (equals J of neutral reference white at input Y).
    j_hk_after : np.ndarray
        Achieved J_HK after radial compensation.
    """
    arr = np.asarray(xyz, dtype=np.float64)
    y_in = arr[..., 1]
    white_xyz = _white_xyz_from_viewing(viewing)
    achrom_xyz = y_in[..., np.newaxis] * white_xyz
    eff_yb = float(viewing.surround_ratio * 100.0) if y_b is None else float(y_b)
    j_target = evaluate_hellwig_2022(achrom_xyz, viewing, y_b=eff_yb).J_HK

    lo = np.full(y_in.shape, 0.15, dtype=np.float64)
    hi = np.full(y_in.shape, 1.50, dtype=np.float64)

    for _ in range(n_iter):
        mid = 0.5 * (lo + hi)
        cand_xyz = arr * mid[..., np.newaxis]
        cand_j_hk = evaluate_hellwig_2022(cand_xyz, viewing, y_b=eff_yb).J_HK
        too_bright = cand_j_hk > j_target
        hi = np.where(too_bright, mid, hi)
        lo = np.where(too_bright, lo, mid)

    k_sol = 0.5 * (lo + hi)
    xyz_comp = arr * k_sol[..., np.newaxis]
    j_after = evaluate_hellwig_2022(xyz_comp, viewing, y_b=eff_yb).J_HK
    return xyz_comp, j_target, j_after
