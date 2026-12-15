"""KHB-0004 Table 4.4. A lumped food node exchanges heat with a finite vessel halo."""

from math import exp, sqrt
from typing import Literal

from pydantic import Field

from .colorimetry import Measurement
from .registry import CATALOG

Material = Literal["porcelain", "stoneware", "slate", "melamine", "oak", "cast_iron"]
Shape = Literal["compact", "fanned", "swoosh", "dome"]
# Conductivity W/m/K, density kg/m³, heat capacity J/kg/K, participating depth m.
MATERIALS = {
    "porcelain": (1.50, 2400, 1050, 0.006),
    "stoneware": (1.25, 2200, 880, 0.007),
    "slate": (2.0, 2700, 753, 0.006),
    "melamine": (0.5, 1500, 1200, 0.004),
    "oak": (0.17, 700, 1700, 0.015),
    "cast_iron": (53.0, 7200, 460, 0.006),
}
# Mass kg, exposed and contact area m² for the reference geometry.
SHAPES = {
    "compact": (0.18, 0.012, 0.006),
    "fanned": (0.18, 0.0264, 0.014),
    "swoosh": (0.045, 0.015, 0.014),
    "dome": (0.12, 0.010, 0.005),
}


def effusivity(k: float, rho: float, cp: float) -> float:
    return sqrt(k * rho * cp)


def integrate(
    material: Material,
    shape: Shape,
    food: float,
    plate: float,
    air: float,
    targets: tuple[float, ...],
) -> tuple[list[float], float | None]:
    k, rho, cp, depth = MATERIALS[material]
    mass, area, base = SHAPES[shape]
    curves = CATALOG["thermal_coefficients"]
    fitted = curves.get(f"{material}-{shape}")
    reference = fitted or curves[f"porcelain-{shape}"]
    conductance = reference["contact_w_k"] * (
        1 if fitted else effusivity(k, rho, cp) / effusivity(1.5, 2400, 1050)
    )
    airside = reference["air_w_m2k"]
    ambient_vapor = 0.5 * exp(17.27 * air / (air + 237.3))
    food_capacity = mass * 3500
    plate_area = base * reference["participating_area_ratio"]
    plate_capacity = plate_area * depth * rho * cp
    crossing = 0.0 if food <= 57.2 else None
    elapsed = 0.0
    values = []
    for target in targets:
        while elapsed < target:
            dt = min(0.5, target - elapsed)
            exchange = conductance * (food - plate)
            radiation = 0.91 * 5.670374419e-8 * ((food + 273.15) ** 4 - (air + 273.15) ** 4)
            evaporation = reference["evaporation_w_m2"] * max(
                0.0, exp(17.27 * food / (food + 237.3)) - ambient_vapor
            )
            loss = area * (airside * (food - air) + radiation + evaporation)
            previous = food
            food -= dt * (exchange + loss) / food_capacity
            plate += (
                dt
                * (exchange - plate_area * reference["plate_air_w_m2k"] * (plate - air))
                / plate_capacity
            )
            if crossing is None and food <= 57.2:
                crossing = elapsed + dt * (previous - 57.2) / (previous - food)
            elapsed += dt
        values.append(food)
    return values, crossing


class Thermal(Measurement):
    material: Material = "porcelain"
    shape: Shape = "compact"
    vessel_temp_c: float = Field(default=21, ge=-10, le=180)
    food_temp_c: float = Field(default=70, ge=0, le=100)
    ambient_c: float = Field(default=21, ge=0, le=45)

    def calculate(self) -> dict[str, object]:
        k, rho, cp, _ = MATERIALS[self.material]
        ef = effusivity(0.45, 1050, 3500)
        ep = effusivity(k, rho, cp)
        times = tuple(float(t) for t in range(0, 1201, 15))
        values, crossing = integrate(
            self.material,
            self.shape,
            self.food_temp_c,
            self.vessel_temp_c,
            self.ambient_c,
            times,
        )
        return dict(
            calibrated_reference=f"{self.material}-{self.shape}" in CATALOG["thermal_coefficients"],
            effusivity=ep,
            interface_temp_c=(ef * self.food_temp_c + ep * self.vessel_temp_c) / (ef + ep),
            temp_at_3min_c=values[12],
            temp_at_5min_c=values[20],
            time_to_57_2c_sec=None if crossing is None else round(crossing * 2) / 2,
            curve=[dict(seconds=t, temp_c=round(v, 2)) for t, v in zip(times, values, strict=True)],
            basis="C",
            ref_ids=["REF-P24", "REF-P25"],
            replication_caveat="Effective coefficients fitted to Table 4.4 under an assumed 50% relative humidity. Other loads are extrapolations. Verify actual food temperature with a probe.",
        )
