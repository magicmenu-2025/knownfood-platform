"""KHB-0003 quality estimates and FSIS tabulated dwell times in SI units."""

import math
from typing import Any

from services.physics.models import (
    Collagen,
    Elevation,
    Emulsion,
    Ethanol,
    Lethality,
    Pan,
    SaltConverter,
    Simulation,
    Taste,
    Umami,
)

# Flat base mass (kg), material specific heat (J/kg K), usable floor (cm²).
PANS = {
    "cast_iron_10in": (1.50, 460, 314),
    "clad_ss_3ply_12in": (1.15, 643, 452),
    "aluminum_10in": (0.60, 893, 314),
    "carbon_steel_12in": (1.25, 486, 415),
    "enameled_ci_6qt": (2.20, 480, 490),
    "copper_lined_10in": (1.40, 385, 314),
    "nonstick_ptfe_10in": (0.55, 893, 314),
    "pyrex_glass_9x13": (1.40, 750, 754),
}
SALT = {
    "diamond_crystal_kosher": 2.8,
    "maldon_flake": 2.8,
    "morton_kosher": 4.8,
    "fine_table_salt": 5.8,
}
# FSIS Revised Appendix A (2021), Tables 2 and 3, pages 35 and 37.
FSIS = "https://fsistraining.fsis.usda.gov/pluginfile.php/17041/mod_resource/content/2/Appendix-A%20.pdf"
CHICKEN_SECONDS = [
    v * 60
    for v in (
        68.4,
        54.3,
        43.2,
        34.4,
        27.5,
        22,
        17.6,
        14.2,
        11.4,
        9.2,
        7.4,
        5.9,
        4.7,
        3.6,
        2.8,
        2.1,
        1.6,
        1.3,
        1,
    )
] + [47.7, 37.7, 29.8, 23.6, 18.7, 14.8, 11.7, 0]
MEAT_SECONDS = [v * 60 for v in (112, 89, 71, 56, 45, 36, 28, 23, 18, 15, 12, 9, 8, 6, 5, 4)] + [
    169,
    134,
    107,
    85,
    67,
    54,
    43,
    34,
    27,
    22,
    17,
    14,
    0,
]


def boiling_point(elevation_ft: float) -> float:
    pressure_mmhg = 760 * (1 - 2.25577e-5 * elevation_ft * 0.3048) ** 5.25588
    return 1730.63 / (8.07131 - math.log10(pressure_mmhg)) - 233.426


def required_hold(product: str, temp_f: float) -> float | None:
    minimum, times = (
        (136, CHICKEN_SECONDS) if product == "chicken_5pct_fat" else (130, MEAT_SECONDS)
    )
    if temp_f < minimum:
        return None
    # Quantize down to the published row, including immediately below zero-dwell rows.
    return times[min(math.floor(temp_f) - minimum, len(times) - 1)]


def simulate(value: Simulation) -> dict[str, Any]:
    if isinstance(value, Elevation):
        bp = boiling_point(value.elevation_ft)
        return {"boiling_point_c": round(bp, 3), "boiling_point_f": round(bp * 1.8 + 32, 3)}
    if isinstance(value, Pan):
        mass, cp, area = PANS[value.cookware_id]
        reserve = mass * cp * max(0, value.preheat_temp_c - 140) / 1000
        evaporation = 2.257 + 0.004184 * (boiling_point(value.elevation_ft) - value.water_start_c)
        return {
            "reserve_kj": round(reserve, 3),
            "water_energy_kj_g": round(evaporation, 4),
            "max_surface_water_g": round(reserve / evaporation, 2),
            "surface_load_kj": round(value.surface_water_g * evaporation, 3),
            "minimum_recovery_s": round(
                max(0, value.surface_water_g * evaporation - reserve) * 1000 / value.burner_watts, 2
            ),
            "floor_cm2": area,
        }
    if isinstance(value, Lethality):
        dwell = required_hold(value.product, value.core_temp_f)
        return {
            "minimum_hold_s": dwell,
            "minimum_hold_min": None if dwell is None else dwell / 60,
            "log_reduction_target": 7.0 if value.product == "chicken_5pct_fat" else 6.5,
            "scope": "Reference dwell at minimum internal temperature throughout. Application requires a validated process, humidity and come-up-time controls and continuous cold-point measurements.",
            "source": FSIS + ("#page=37" if value.product == "chicken_5pct_fat" else "#page=35"),
        }
    if isinstance(value, Collagen):
        return {
            "estimated_hours_to_80pct": round(
                4 * math.exp(115 / 0.008314 * (1 / (value.temp_c + 273.15) - 1 / 363.75)), 3
            ),
            "activation_energy_kj_mol": 115,
        }
    if isinstance(value, Umami):
        baseline = value.glu_mg_100g + 0.077 * value.asp_mg_100g
        multiplier = 1 + 1.218 * (value.imp_mg_100g + 2.30 * value.gmp_mg_100g)
        return {
            "euc_mg_100g": round(baseline * multiplier, 3),
            "baseline_mg_100g": baseline,
            "synergy_multiplier": round(multiplier, 3) if baseline else None,
        }
    if isinstance(value, Emulsion):
        speed = (
            2
            * 9.80665
            * (value.droplet_radius_um * 1e-6) ** 2
            * value.density_difference_kg_m3
            / (9 * value.viscosity_cp * 1e-3)
        )
        return {"creaming_mm_per_min": round(speed * 60000, 6)}
    if isinstance(value, Ethanol):
        fixed = {"flambe": 75.0, "stirred_off_heat": 85.0, "overnight_cold": 70.0}
        if value.method in fixed:
            return {"retained_pct": fixed[value.method], "basis": "USDA retention factor"}
        anchors = [(0, 100), (15, 40), (30, 35), (60, 25), (90, 20), (120, 10), (150, 5)]
        for (t1, p1), (t2, p2) in zip(anchors, anchors[1:], strict=False):
            if value.minutes <= t2:
                return {
                    "retained_pct": round(p1 + (p2 - p1) * (value.minutes - t1) / (t2 - t1), 2),
                    "basis": "Piecewise linear estimate between retention factors",
                }
        return {"retained_pct": 5, "basis": "Last tabulated value at 150 minutes"}
    if isinstance(value, SaltConverter):
        return {
            "salt_g": round(value.teaspoons * SALT[value.salt], 3),
            "grams_per_tsp": SALT[value.salt],
        }
    raise ValueError("Unknown calculator")


# Grams of correction per 100 g of the prepared dish. Trials are alternatives.
TASTE = {
    "flat": ("Insufficient salt or bright acidity", "salt", 0.1, 0.1),
    "salty_hollow": ("Missing complementary glutamate or nucleotide", "dried shiitake", 0.2, 0.5),
    "watery": ("Low continuous-phase viscosity", "gelatin", 0.5, 1.0),
    "sharp": ("Excess unbuffered acidity", "sugar", 0.25, 1.0),
    "heavy_cloying": ("Excess fat coating or sweetness", "lemon juice", 0.5, 1.5),
    "muddy": ("Loss of volatile aromatics", "fresh herb garnish", 0, 0),
    "one_dimensional": ("Uniform texture or seasoning", "crisp garnish", 0, 0),
    "greasy_broken": ("Emulsion coalescence", "xanthan", 0.1, 0.2),
    "harsh_bitter": ("Scorched solids or excess tannins", "sugar after decanting", 0.25, 0.5),
}


def diagnose(value: Taste) -> dict[str, Any]:
    cause, lever, low, high = TASTE[value.symptom]
    if value.symptom == "flat" and value.salinity_pct is not None:
        if value.salinity_pct >= 0.8:
            lever, low, high = "lemon juice", 0.25, 0.5
        else:
            low = high = min(0.1, 0.8 - value.salinity_pct)
    return {
        "symptom": value.symptom,
        "hypothesis": cause,
        "lever": lever,
        "trial_g": [round(value.dish_weight_g * x / 100, 3) for x in (low, high)] if high else None,
        "serving_temp_c": value.serving_temp_c,
        "observed_ph": value.ph,
        "retest": "Weigh a test portion and retaste at the intended service temperature.",
        "timing": "Apply immediately before service."
        if value.symptom == "one_dimensional"
        else "Add herbs below 60 °C."
        if value.symptom == "muddy"
        else "Adjust incrementally.",
        "spec_ref": "kf:spec:ktm-5102",
    }
