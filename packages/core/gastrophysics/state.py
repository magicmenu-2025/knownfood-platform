"""Additive terminal-state contract shared by Stack 2, the gateway and the pass audit."""

from typing import Annotated

from pydantic import Field, StrictBool

from .colorimetry import Lab, Measurement

Nonnegative = Annotated[float, Field(ge=0)]
Percent = Annotated[float, Field(ge=0, le=100)]


class PlatingState(Measurement):
    vessel_sku: str = Field(min_length=1, max_length=80)
    vessel_cie_lab: Lab
    vessel_lrv: Percent
    vessel_temp_c: float = Field(ge=-10, le=180)
    well_fill_pct: Nonnegative
    delboeuf_ratio: Nonnegative
    min_adjacent_de00: Nonnegative
    food_to_plate_de00: Nonnegative
    clinical_delta_lrv: Percent
    height_to_width_ratio: Nonnegative | None = None
    visual_com_offset_pct: Percent | None = None
    thermal_survival_sec: Nonnegative | None = None
    max_yield_stress_pa: Nonnegative
    syneresis_detected: StrictBool | None = None
    rim_anomalies: Annotated[int, Field(ge=0)] | None = None
