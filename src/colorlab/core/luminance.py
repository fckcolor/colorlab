"""Luminance scaling, patch grid generation, and pipeline shift diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from colorlab.core.color_spaces import y_to_lstar
from colorlab.core.conversions import (
    oklab_to_oklch,
    oklch_to_oklab,
    xyz_to_oklab,
    xyz_to_uv_prime,
)


def scale_xyz_to_luminance(xyz: np.ndarray, y_target: float) -> np.ndarray:
    """Scale CIE XYZ radially to match exact physical luminance Y = y_target.

    Preserves chromaticity (x, y), (u', v'), and Oklab hue h identically,
    while scaling Oklab (L, a, b) by (y_target / Y)^(1/3).
    """
    arr = np.asarray(xyz, dtype=np.float64)
    Y = arr[..., 1:2]
    safe_Y = np.where(np.abs(Y) > 1e-15, Y, 1.0)
    scale = np.where(np.abs(Y) > 1e-15, float(y_target) / safe_Y, 0.0)
    return arr * scale


def generate_oklch_grid(
    n_hues: int = 24,
    n_chromas: int = 8,
    L_init: float = 0.6,
    chroma_max: float = 0.15,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Build a (n_hues, n_chromas) Oklch & Oklab stimulus grid."""
    hues = np.linspace(0.0, 360.0, n_hues, endpoint=False, dtype=np.float64)
    chromas = np.linspace(0.0, chroma_max, n_chromas, dtype=np.float64)
    H, C = np.meshgrid(hues, chromas, indexing="ij")
    L = np.full_like(H, float(L_init))
    oklch = np.stack([L, C, H], axis=-1)
    oklab = oklch_to_oklab(oklch)
    return hues, chromas, oklch, oklab


def angular_diff_deg(h_actual: np.ndarray, h_ref: np.ndarray) -> np.ndarray:
    """Signed shortest angular difference (h_actual - h_ref) in [-180, 180]."""
    return (h_actual - h_ref + 180.0) % 360.0 - 180.0


@dataclass(frozen=True)
class StageShiftMetrics:
    """Colorimetric shift summary between two pipeline stages."""

    stage_name: str
    delta_Y: np.ndarray
    delta_L: np.ndarray
    delta_C: np.ndarray
    delta_h_deg: np.ndarray
    delta_uv: np.ndarray

    @property
    def max_abs_dY(self) -> float:
        return float(np.max(np.abs(self.delta_Y)))

    @property
    def max_abs_dL(self) -> float:
        return float(np.max(np.abs(self.delta_L)))

    @property
    def max_abs_dC(self) -> float:
        return float(np.max(np.abs(self.delta_C)))

    @property
    def max_abs_dh_deg(self) -> float:
        return float(np.max(np.abs(self.delta_h_deg)))

    @property
    def max_duv(self) -> float:
        return float(np.max(self.delta_uv))


def _compute_stage_shift(
    stage_name: str,
    xyz_ref: np.ndarray,
    xyz_actual: np.ndarray,
    exact_d65: bool = True,
    chroma_mask_threshold: float = 1e-6,
) -> StageShiftMetrics:
    oklch_ref = oklab_to_oklch(xyz_to_oklab(xyz_ref, exact_d65=exact_d65))
    oklch_act = oklab_to_oklch(xyz_to_oklab(xyz_actual, exact_d65=exact_d65))
    uv_ref = xyz_to_uv_prime(xyz_ref)
    uv_act = xyz_to_uv_prime(xyz_actual)

    dY = xyz_actual[..., 1] - xyz_ref[..., 1]
    dL = oklch_act[..., 0] - oklch_ref[..., 0]
    dC = oklch_act[..., 1] - oklch_ref[..., 1]
    raw_dh = angular_diff_deg(oklch_act[..., 2], oklch_ref[..., 2])
    dh = np.where(oklch_ref[..., 1] > chroma_mask_threshold, raw_dh, 0.0)
    duv = np.hypot(uv_act[..., 0] - uv_ref[..., 0], uv_act[..., 1] - uv_ref[..., 1])
    return StageShiftMetrics(
        stage_name=stage_name,
        delta_Y=dY,
        delta_L=dL,
        delta_C=dC,
        delta_h_deg=dh,
        delta_uv=duv,
    )


@dataclass(frozen=True)
class PipelineAuditReport:
    """End-to-end shift audit across scaling, HK compensation, and display encoding."""

    pre_to_y_scaled: StageShiftMetrics
    y_scaled_to_compensated: StageShiftMetrics
    y_scaled_to_display_orig: StageShiftMetrics
    compensated_to_display_comp: StageShiftMetrics
    lstar_eq_residual: np.ndarray

    @property
    def max_abs_lstar_eq_residual(self) -> float:
        return float(np.max(np.abs(self.lstar_eq_residual)))


def audit_pipeline_shifts(
    xyz_initial: np.ndarray,
    xyz_y_scaled: np.ndarray,
    xyz_compensated: np.ndarray,
    xyz_display_orig: np.ndarray,
    xyz_display_comp: np.ndarray,
    gamma_obj_after_comp: np.ndarray,
    y_target: float,
    exact_d65: bool = True,
) -> PipelineAuditReport:
    """Measure Oklab (L, C, h), luminance Y, and chromaticity u'v' shifts at every stage."""
    lstar_target = float(y_to_lstar(y_target))
    lstar_comp = y_to_lstar(xyz_compensated[..., 1])
    lstar_eq_comp = lstar_comp * gamma_obj_after_comp
    residual = lstar_eq_comp - lstar_target

    return PipelineAuditReport(
        pre_to_y_scaled=_compute_stage_shift(
            "Initial Oklab -> Y-scaled", xyz_initial, xyz_y_scaled, exact_d65
        ),
        y_scaled_to_compensated=_compute_stage_shift(
            "Y-scaled -> HK-compensated", xyz_y_scaled, xyz_compensated, exact_d65
        ),
        y_scaled_to_display_orig=_compute_stage_shift(
            "Y-scaled -> Display (Orig)", xyz_y_scaled, xyz_display_orig, exact_d65
        ),
        compensated_to_display_comp=_compute_stage_shift(
            "HK-compensated -> Display (Comp)",
            xyz_compensated,
            xyz_display_comp,
            exact_d65,
        ),
        lstar_eq_residual=residual,
    )
