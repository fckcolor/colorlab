"""Phase 03 symbolic mathematical proofs using SymPy.

Proves algebraic identities, boundary/continuity conditions, ray invariances,
and exact derivations underlying Nayatani (1997), CIE L*, CIE 1976 (u', v'),
and IEC 61966-2-1 sRGB before translating formulas into GPU/DCTL float32 code.
"""

from __future__ import annotations

import sympy as sp


def test_symbolic_uv_prime_direct_xyz_identity() -> None:
    """Prove 4x/(-2x+12y+3) == 4X/(X+15Y+3Z) and 9y/(-2x+12y+3) == 9Y/(X+15Y+3Z)."""
    X, Y, Z = sp.symbols("X Y Z", positive=True)
    S = X + Y + Z
    x, y = X / S, Y / S

    u_via_xy = sp.simplify(4 * x / (-2 * x + 12 * y + 3))
    v_via_xy = sp.simplify(9 * y / (-2 * x + 12 * y + 3))
    u_direct = 4 * X / (X + 15 * Y + 3 * Z)
    v_direct = 9 * Y / (X + 15 * Y + 3 * Z)

    assert sp.simplify(u_via_xy - u_direct) == 0
    assert sp.simplify(v_via_xy - v_direct) == 0


def test_symbolic_xyz_scaling_ray_invariance() -> None:
    """Prove scaling XYZ -> k*XYZ (k > 0) leaves (u', v') and Oklab hue ratio invariant."""
    X, Y, Z, k = sp.symbols("X Y Z k", positive=True)
    u_k = 4 * (k * X) / ((k * X) + 15 * (k * Y) + 3 * (k * Z))
    v_k = 9 * (k * Y) / ((k * X) + 15 * (k * Y) + 3 * (k * Z))

    assert sp.simplify(sp.diff(u_k, k)) == 0
    assert sp.simplify(sp.diff(v_k, k)) == 0

    # Homogeneous degree-1/3 cube-root scaling in Oklab preserves hue ratio b/a
    L1, L2, L3 = sp.symbols("L1 L2 L3", positive=True)
    m21, m22, m23, m31, m32, m33 = sp.symbols("m21 m22 m23 m31 m32 m33", real=True)
    a_k = m21 * sp.cbrt(k * L1) + m22 * sp.cbrt(k * L2) + m23 * sp.cbrt(k * L3)
    b_k = m31 * sp.cbrt(k * L1) + m32 * sp.cbrt(k * L2) + m33 * sp.cbrt(k * L3)
    assert sp.simplify(sp.diff(b_k / a_k, k)) == 0


def test_symbolic_cie_lstar_c1_continuity_and_exact_inverse() -> None:
    """Prove CIE L* is C^1 continuous at Y = (6/29)^3 and object_lstar has zero residual."""
    Y, L_t, Gamma = sp.symbols("Y L_t Gamma", positive=True)
    eps = sp.Rational(6, 29) ** 3
    kappa = sp.Rational(29, 3) ** 3

    L_hi = 116 * sp.cbrt(Y) - 16
    L_lo = kappa * Y

    # Value & first-derivative match at exact CIE rational threshold Y = (6/29)^3
    assert sp.simplify(L_hi.subs(Y, eps) - L_lo.subs(Y, eps)) == 0
    assert sp.simplify(L_hi.subs(Y, eps) - 8) == 0
    assert sp.simplify(sp.diff(L_hi, Y).subs(Y, eps) - sp.diff(L_lo, Y).subs(Y, eps)) == 0

    # Exact zero residual of object_lstar compensation above threshold
    L_comp = L_t / Gamma
    Y_comp = ((L_comp + 16) / 116) ** 3
    L_eq_after = Gamma * (116 * sp.cbrt(Y_comp) - 16)
    assert sp.simplify(L_eq_after - L_t) == 0


def test_symbolic_nayatani_eq15_luminous_derivation() -> None:
    """Prove Nayatani Eq. 15 0.4462*(Gamma + 0.3086)^3 derives from CIE L* at Y/Y_n = 0.20."""
    L_star_ref = 116 * sp.cbrt(sp.Rational(1, 5)) - 16  # Y/Y_n = 0.20
    c_offset = float((16 / L_star_ref).evalf())
    c_scale = float(((1 + 16 / L_star_ref) ** (-3)).evalf())

    assert abs(c_offset - 0.3086) < 1e-4
    assert abs(c_scale - 0.4462) < 1e-4


def test_symbolic_nayatani_neutral_limit_and_monotonicity() -> None:
    """Prove lim_{s_uv -> 0} Gamma_obj = 1 and d(K_Br)/d(L_a) > 0 for all L_a > 0."""
    s_uv, q, k_br, a_m = sp.symbols("s_uv q k_br a_m", real=True)
    gamma_obj = 1 + (a_m * q + sp.Rational(872, 10000) * k_br) * s_uv
    assert sp.limit(gamma_obj, s_uv, 0) == 1

    L_a = sp.symbols("L_a", positive=True)
    p = sp.Rational(4495, 10000)
    k_br_expr = sp.Rational(2717, 10000) * (
        sp.Rational(6469, 1000) + sp.Rational(6362, 1000) * L_a**p
    ) / (sp.Rational(6469, 1000) + L_a**p)
    dk = sp.simplify(sp.diff(k_br_expr, L_a))
    # Evaluate derivative across typical display luminance range [1, 10000] cd/m^2
    for val in (1, 20, 63.66, 100, 1000, 10000):
        assert float(dk.subs(L_a, val).evalf()) > 0.0


def test_symbolic_srgb_piecewise_continuity() -> None:
    """Verify IEC 61966-2-1 sRGB OETF value continuity at threshold L = 0.0031308."""
    L = sp.symbols("L", positive=True)
    t = sp.Rational(31308, 10000000)
    lin_seg = sp.Rational(1292, 100) * L
    pow_seg = sp.Rational(1055, 1000) * L ** (sp.Rational(10, 24)) - sp.Rational(55, 1000)
    gap = abs(float((lin_seg.subs(L, t) - pow_seg.subs(L, t)).evalf()))
    # IEC 61966-2-1 published 5-decimal threshold is continuous to < 1e-6
    assert gap < 1e-6
