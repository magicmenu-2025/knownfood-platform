"""Herschel–Bulkley stress in Pa, geometry in SI units (KHB-0004, REF-P20)."""

from typing import Literal

from pydantic import Field

from .colorimetry import Measurement

Mode = Literal["home", "commercial", "clinical_iddsi"]


class Rheology(Measurement):
    mode: Mode = "home"
    iddsi_level: Literal[4, 5] | None = None
    yield_stress_pa: float = Field(ge=0, le=5000)
    viscosity_50: float = Field(gt=0, le=1000, description="Apparent viscosity at 50/s in Pa.s")
    flow_index_n: float = Field(gt=0, le=3)
    shear_rate: float = Field(default=50, ge=0, le=10000)
    height_m: float = Field(default=0.003, gt=0, le=0.25)
    radius_m: float = Field(default=0.04, ge=0.0001, le=0.5)
    density_kg_m3: float = Field(default=1050, gt=0, le=3000)
    surface_tension_n_m: float = Field(default=0.05, gt=0, le=1)
    adjacent_crisp_aw: float = Field(default=1, ge=0, le=1)
    sauce_aw: float = Field(default=0.98, ge=0, le=1)
    transit_sec: float = Field(default=60, ge=0, le=3600)
    finish: Literal["pool", "swoosh", "dots", "oil", "dam", "plinth", "foam", "rigid_gel"] = "pool"

    def calculate(self) -> dict[str, object]:
        stress = self.yield_stress_pa
        consistency = (50 * self.viscosity_50 - stress) / 50**self.flow_index_n
        if consistency < 0:
            raise ValueError("Apparent stress at 50/s must reach the measured yield stress")
        op: str | None
        if self.mode == "clinical_iddsi":
            if self.finish in {"foam", "rigid_gel"} or self.iddsi_level is None:
                op = None
            elif self.iddsi_level == 4:
                op = "PO-24" if 80 <= stress <= 150 else None
            else:
                op = "PO-25"
        elif self.adjacent_crisp_aw < 0.60 and self.sauce_aw > 0.90 and stress < 5:
            op = "PO-15"
        elif self.finish == "oil" and stress == 0:
            op = "PO-14"
        elif self.finish == "dots" and 20 <= stress <= 55:
            op = "PO-13"
        elif self.finish == "dam" and stress >= 18:
            op = "PO-06"
        elif self.finish == "swoosh" and 18 <= stress <= 35 and self.transit_sec <= 90:
            op = "PO-05"
        elif stress < 5:
            op = "PO-12"
        else:
            op = "PO-04"
        gravity = self.density_kg_m3 * 9.80665 * self.height_m
        return dict(
            operation=op,
            consistency_pa_sn=consistency,
            shear_stress_pa=stress + consistency * self.shear_rate**self.flow_index_n,
            thin_film_pa=gravity * self.height_m / self.radius_m,
            slump_pa=gravity / 2,
            capillary_pa=self.surface_tension_n_m * self.height_m / self.radius_m**2,
            requires_bedside_tests=self.mode == "clinical_iddsi",
            ref_ids=["REF-P18", "REF-P20"],
        )
