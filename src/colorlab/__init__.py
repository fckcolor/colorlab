"""Chromance — Helmholtz-Kohlrausch (HK) Color Science Library."""

from __future__ import annotations

from typing import Any

__version__ = "3.14.0"
__version_info__ = (3, 14, 0)

from colorlab.calibration import (
    BRIGHT_DISPLAY_100,
    NAYATANI_REF_64,
    SRGB_OFFICE_20,
    VIEWING_PRESETS,
    ViewingConditions,
    encode_xyz_for_srgb_display,
    srgb_eotf,
    srgb_oetf,
)
from colorlab.compensation import (
    CompensationConstraints,
    CompensationMode,
    CompensationResult,
    GamutStrategy,
    GridAnalysisResult,
    compensate_hk,
    run_hk_grid_analysis,
)
from colorlab.models import (
    Hellwig2022Result,
    NayataniResult,
    compensate_hellwig_2022_radial,
    evaluate_hellwig_2022,
    evaluate_nayatani_1997,
    gamma_luminous_nayatani1997,
    gamma_object_nayatani1997,
)

_LAZY_ANALYSIS_EXPORTS = frozenset({
    "DCTL_SNIPPETS",
    "ModelComparisonReport",
    "SymbolicDiagnostics",
    "build_toolchain_json_payload",
    "compare_nayatani_vs_hellwig",
    "compute_sympy_diagnostics",
    "get_toolchain_versions",
})


def __getattr__(name: str) -> Any:
    """Lazily load heavy SymPy/SciPy toolchain symbols on first access."""
    if name in _LAZY_ANALYSIS_EXPORTS:
        from colorlab import analysis as _analysis

        return getattr(_analysis, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def main() -> None:
    """CLI entrypoint printing a quick HK summary."""
    res = run_hk_grid_analysis(viewing=BRIGHT_DISPLAY_100, mode="object_lstar")
    g_obj = res.compensation.nayatani_before.gamma_obj
    g_lum = res.compensation.nayatani_before.gamma_lum
    print(f"Chromance v{__version__} — ColorLab HK Analysis (Nayatani 1997)")
    print(f"Viewing: {res.viewing.name} | Method: {res.viewing.method}")
    print(f"Gamma_obj (L*_eq/L*): min={g_obj.min():.4f}, max={g_obj.max():.4f}, mean={g_obj.mean():.4f}")
    print(f"Gamma_lum (L_eq/L):   min={g_lum.min():.4f}, max={g_lum.max():.4f}, mean={g_lum.mean():.4f}")
    print(f"Display Orig Gamut:   {res.display_orig.gamut_report.summary_line()}")
    print(f"Max |L*_eq residual|: {res.audit.max_abs_lstar_eq_residual:.2e}")


__all__ = [
    "__version__",
    "__version_info__",
    "BRIGHT_DISPLAY_100",
    "DCTL_SNIPPETS",
    "NAYATANI_REF_64",
    "SRGB_OFFICE_20",
    "VIEWING_PRESETS",
    "CompensationConstraints",
    "CompensationMode",
    "CompensationResult",
    "GamutStrategy",
    "GridAnalysisResult",
    "Hellwig2022Result",
    "ModelComparisonReport",
    "NayataniResult",
    "SymbolicDiagnostics",
    "ViewingConditions",
    "build_toolchain_json_payload",
    "compare_nayatani_vs_hellwig",
    "compensate_hellwig_2022_radial",
    "compensate_hk",
    "compute_sympy_diagnostics",
    "encode_xyz_for_srgb_display",
    "evaluate_hellwig_2022",
    "evaluate_nayatani_1997",
    "gamma_luminous_nayatani1997",
    "gamma_object_nayatani1997",
    "get_toolchain_versions",
    "main",
    "run_hk_grid_analysis",
    "srgb_eotf",
    "srgb_oetf",
]
