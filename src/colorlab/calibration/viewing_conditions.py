"""Viewing condition definitions and calibrated presets for HK analysis."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np

from colorlab.core.color_spaces import D65_XY
from colorlab.core.conversions import xy_to_uv_prime

NayataniMethod = Literal["VCC", "VAC"]


@dataclass(frozen=True)
class ViewingConditions:
    """Photometric viewing conditions for Helmholtz-Kohlrausch modeling.

    Attributes
    ----------
    name
        Human-readable preset name.
    L_white
        Display peak white luminance in cd/m^2.
    surround_ratio
        Adapting luminance fraction of white (typically 0.20 for 20% gray surround).
    L_a
        Adapting luminance in cd/m^2 (must be strictly positive).
    white_xy
        Reference white CIE 1931 (x, y) chromaticity coordinates.
    method
        Nayatani (1997) estimation method: "VCC" (Variable Chromatic Color)
        or "VAC" (Variable Achromatic Color).
    """

    name: str
    L_white: float
    surround_ratio: float
    L_a: float
    white_xy: np.ndarray = D65_XY
    method: NayataniMethod = "VCC"

    def __post_init__(self) -> None:
        if not np.isfinite(self.L_a) or self.L_a <= 0.0:
            raise ValueError(f"Adapting luminance L_a must be finite and > 0 cd/m^2, got {self.L_a}")
        if not np.isfinite(self.L_white) or self.L_white <= 0.0:
            raise ValueError(f"Peak white luminance L_white must be finite and > 0, got {self.L_white}")
        if not np.isfinite(self.surround_ratio) or self.surround_ratio <= 0.0 or self.surround_ratio > 1.0:
            raise ValueError(f"Surround ratio must be finite in (0, 1], got {self.surround_ratio}")
        if self.method not in ("VCC", "VAC"):
            raise ValueError(f"Nayatani method must be 'VCC' or 'VAC', got {self.method!r}")

    @property
    def white_uv_prime(self) -> np.ndarray:
        return xy_to_uv_prime(self.white_xy)

    def with_overrides(
        self,
        *,
        L_a: float | None = None,
        method: NayataniMethod | None = None,
        name: str | None = None,
    ) -> ViewingConditions:
        new_la = self.L_a if L_a is None else float(L_a)
        return ViewingConditions(
            name=self.name if name is None else name,
            L_white=self.L_white,
            surround_ratio=self.surround_ratio,
            L_a=new_la,
            white_xy=self.white_xy,
            method=self.method if method is None else method,
        )


# Calibrated presets
SRGB_OFFICE_20 = ViewingConditions(
    name="sRGB Reference (L_w=100, L_a=20 cd/m²)",
    L_white=100.0,
    surround_ratio=0.20,
    L_a=20.0,
    white_xy=D65_XY,
    method="VCC",
)

NAYATANI_REF_64 = ViewingConditions(
    name="Nayatani 1997 Ref (1000 lx, L_a=63.66 cd/m²)",
    L_white=318.3,
    surround_ratio=0.20,
    L_a=63.66,
    white_xy=D65_XY,
    method="VCC",
)

BRIGHT_DISPLAY_100 = ViewingConditions(
    name="Bright Display (L_w=500, L_a=100 cd/m²)",
    L_white=500.0,
    surround_ratio=0.20,
    L_a=100.0,
    white_xy=D65_XY,
    method="VCC",
)

VIEWING_PRESETS: dict[str, ViewingConditions] = {
    "sRGB Reference (20 cd/m²)": SRGB_OFFICE_20,
    "Nayatani 1997 Ref (63.66 cd/m²)": NAYATANI_REF_64,
    "Bright Display (100 cd/m²)": BRIGHT_DISPLAY_100,
}
