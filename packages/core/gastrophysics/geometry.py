from math import pi, sqrt
from typing import Literal

from pydantic import Field

from .colorimetry import Measurement

Tier = Literal["home", "bistro", "fine_dining", "commercial", "clinical_iddsi"]
Template = Literal["asymmetric", "diagonal", "radial", "plinth", "clinical"]
LAYOUTS = {
    "asymmetric": [(0.22, 240), (0.28, 150), (0.35, 30)],
    "diagonal": [(0.0, 0), (0.50, 210), (0.50, 30)],
    "radial": [(0.0, 0), (0.0, 0), (0.25, 90)],
    "plinth": [(0.10, 270), (0.10, 270), (0.40, 30)],
    "clinical": [(0.35, 270), (0.40, 150), (0.40, 30)],
}
BANDS = {
    "home": (50, 65),
    "bistro": (50, 65),
    "fine_dining": (35, 55),
    "commercial": (65, 75),
    "clinical_iddsi": (65, 75),
}


class Geometry(Measurement):
    diameter_cm: float = Field(gt=0, le=100)
    rim_cm: float = Field(ge=0, le=50)
    footprint_cm2: float = Field(gt=0, le=8000)
    service_tier: Tier = "home"
    template: Template = "asymmetric"
    wide_rim: bool = False
    colored_rim: bool = False
    height_to_width_ratio: float = Field(default=0.45, ge=0, le=5)
    visual_com_offset_pct: float = Field(default=0, ge=0, le=100)

    def calculate(self) -> dict[str, object]:
        well = self.diameter_cm - 2 * self.rim_cm
        if well <= 0:
            raise ValueError("Rim leaves no active well")
        well_area = pi * (well / 2) ** 2
        well_fill = 100 * self.footprint_cm2 / well_area
        total_fill = 100 * self.footprint_cm2 / (pi * (self.diameter_cm / 2) ** 2)
        ratio = self.diameter_cm / (2 * sqrt(self.footprint_cm2 / pi))
        low, high = BANDS[self.service_tier]
        return dict(
            well_area_cm2=well_area,
            well_fill_pct=well_fill,
            total_fill_pct=total_fill,
            delboeuf_ratio=ratio,
            framing_study=dict(
                wide_rim_area_change_pct=10 if self.wide_rim else None,
                colored_rim_area_change_pct=3 if self.colored_rim else None,
                caveat="Photograph-based group estimates for perceived area. Individual intake cannot be inferred.",
            ),
            perception="assimilation"
            if 1.15 <= ratio <= 1.35
            else "contrast"
            if ratio > 1.65
            else "intermediate",
            fill_pass=low <= well_fill <= high
            and (self.service_tier != "fine_dining" or 30 <= total_fill <= 45),
            balance_pass=self.visual_com_offset_pct <= 15,
            height_pass=0.35 <= self.height_to_width_ratio <= 0.65,
            height_exceeds_cap=self.height_to_width_ratio > 0.75,
            spatial_coordinate_map=LAYOUTS[self.template],
            ref_ids=["REF-P10", "REF-P13", "REF-P14", "REF-P23"],
        )
