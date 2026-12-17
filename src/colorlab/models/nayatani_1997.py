"""Nayatani (1997) Helmholtz-Kohlrausch (HK) effect model.

Reference:
    Nayatani, Y. (1997). Simple estimation methods for the
    Helmholtz-Kohlrausch effect. Color Research & Application, 22(6), 385-401.

Equations implemented:
    - K_Br(L_a): Adapting luminance factor (Eq. 5; unity near 63.66 cd/m^2)
    - q(theta): Hue-dependent 4-harmonic Fourier series (Eq. 6)
    - s_uv: CIE 1976 UCS saturation = 13 * sqrt((u' - u'_c)^2 + (v' - v'_c)^2)
    - Gamma_obj (VCC / VAC): Object-color equivalent lightness ratio L*_eq / L*
      (Eqs. 11 & 12)
    - Gamma_lum (VCC / VAC): Luminous-color equivalent luminance ratio L_eq / L
      = 0.4462 * (Gamma_obj + 0.3086)^3 (Eq. 15, anchored at Y/Y_n = 0.20)
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from colorlab.calibration.viewing_conditions import NayataniMethod, ViewingConditions
from colorlab.core.color_spaces import D65_UV_PRIME
from colorlab.core.conversions import xyz_to_uv_prime

NAYATANI_METHOD_COEFFICIENTS: dict[NayataniMethod, float] = {
    "VCC": -0.866,
    "VAC": -0.134,
}


def coefficient_k_br(L_a: np.ndarray | float) -> np.ndarray:
    """Nayatani (1997) adapting luminance factor K_Br(L_a) [L_a in cd/m^2]."""
    la = np.asarray(L_a, dtype=np.float64)
    if not np.all(np.isfinite(la)) or np.any(la <= 0.0):
        raise ValueError("Adapting luminance L_a must be finite and strictly positive (> 0 cd/m^2).")
    la_pow = np.power(la, 0.4495)
    return 0.2717 * (6.469 + 6.362 * la_pow) / (6.469 + la_pow)


def coefficient_q(theta_rad: np.ndarray | float) -> np.ndarray:
    """Nayatani (1997) hue-angle function q(theta), theta = atan2(v'-v'_c, u'-u'_c)."""
    t = np.asarray(theta_rad, dtype=np.float64)
    return (
        -0.01585
        - 0.03017 * np.cos(t)
        - 0.04556 * np.cos(2.0 * t)
        - 0.02667 * np.cos(3.0 * t)
        - 0.00295 * np.cos(4.0 * t)
        + 0.14592 * np.sin(t)
        + 0.05084 * np.sin(2.0 * t)
        - 0.01900 * np.sin(3.0 * t)
        - 0.00764 * np.sin(4.0 * t)
    )


def cieluv_saturation(
    uv_prime: np.ndarray,
    white_uv_prime: np.ndarray = D65_UV_PRIME,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute CIE 1976 saturation s_uv and hue angle theta (radians)."""
    uv = np.asarray(uv_prime, dtype=np.float64)
    w = np.asarray(white_uv_prime, dtype=np.float64)
    du = uv[..., 0] - w[0]
    dv = uv[..., 1] - w[1]
    s_uv = 13.0 * np.hypot(du, dv)
    theta = np.arctan2(dv, du)
    return s_uv, theta


def gamma_object_nayatani1997(
    uv_prime: np.ndarray,
    white_uv_prime: np.ndarray = D65_UV_PRIME,
    L_a: float = 100.0,
    method: NayataniMethod = "VCC",
) -> np.ndarray:
    """Object-color HK factor Gamma_obj = L*_eq / L* (Nayatani 1997 Eqs. 11-12).

    Important: Gamma_obj is a CIE L* (lightness) multiplier, NOT a linear
    luminance multiplier. To convert to linear luminance Y, either invert
    through CIE L* (L*_comp = L*_target / Gamma_obj) or use
    gamma_luminous_nayatani1997().
    """
    if method not in NAYATANI_METHOD_COEFFICIENTS:
        raise ValueError(f"Unsupported Nayatani method {method!r}; expected 'VCC' or 'VAC'.")
    k_br = coefficient_k_br(L_a)
    s_uv, theta = cieluv_saturation(uv_prime, white_uv_prime)
    q = coefficient_q(theta)
    a_method = NAYATANI_METHOD_COEFFICIENTS[method]
    raw = 1.0 + (a_method * q + 0.0872 * k_br) * s_uv
    return np.maximum(raw, 0.25)


def gamma_luminous_nayatani1997(
    uv_prime: np.ndarray,
    white_uv_prime: np.ndarray = D65_UV_PRIME,
    L_a: float = 100.0,
    method: NayataniMethod = "VCC",
) -> np.ndarray:
    """Luminous-color HK luminance ratio L_eq / L (Nayatani 1997 Eq. 15)."""
    g_obj = gamma_object_nayatani1997(uv_prime, white_uv_prime, L_a=L_a, method=method)
    return np.maximum(0.4462 * np.power(g_obj + 0.3086, 3.0), 0.1)


@dataclass(frozen=True)
class NayataniResult:
    """Full intermediate and output quantities of the Nayatani (1997) model."""

    uv_prime: np.ndarray
    s_uv: np.ndarray
    theta_rad: np.ndarray
    q: np.ndarray
    k_br: float
    gamma_obj: np.ndarray
    gamma_lum: np.ndarray
    method: NayataniMethod
    L_a: float


def evaluate_nayatani_1997(
    xyz: np.ndarray,
    viewing: ViewingConditions,
) -> NayataniResult:
    """Evaluate Nayatani (1997) HK model directly on CIE XYZ tristimulus values."""
    arr = np.asarray(xyz, dtype=np.float64)
    w_uv = viewing.white_uv_prime
    uv = xyz_to_uv_prime(arr, black_uv_prime=w_uv)
    k_br = float(coefficient_k_br(viewing.L_a))
    s_uv, theta = cieluv_saturation(uv, w_uv)
    q = coefficient_q(theta)
    a_method = NAYATANI_METHOD_COEFFICIENTS[viewing.method]

    # Guard dark/degenerate tristimulus values identically to C++/Metal/GLSL (Y > 1e-6, denom > 1e-6)
    denom = arr[..., 0] + 15.0 * arr[..., 1] + 3.0 * arr[..., 2]
    valid = (arr[..., 1] > 1e-6) & (denom > 1e-6)
    s_uv = np.where(valid, s_uv, 0.0)
    theta = np.where(valid, theta, 0.0)
    g_obj_raw = np.maximum(1.0 + (a_method * q + 0.0872 * k_br) * s_uv, 0.25)
    g_obj = np.where(valid, g_obj_raw, 1.0)
    g_lum = np.where(valid, np.maximum(0.4462 * np.power(g_obj + 0.3086, 3.0), 0.1), 1.0)
    return NayataniResult(
        uv_prime=uv,
        s_uv=s_uv,
        theta_rad=theta,
        q=q,
        k_br=k_br,
        gamma_obj=g_obj,
        gamma_lum=g_lum,
        method=viewing.method,
        L_a=viewing.L_a,
    )
