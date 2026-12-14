"""Named control windows from Volume III. Values are planned process parameters."""

from typing import NamedTuple


class Window(NamedTuple):
    parameter: str
    low: float
    high: float
    rule: str


WINDOWS = {
    "UO-01": Window("salt_pct_raw", 0.5, 2, "R2"),
    "UO-02": Window("brine_pct", 1.2, 6, "R2"),
    "UO-03": Window("cure_storage_c", 1, 4, "W3"),
    "UO-04": Window("alkaline_contact_min", 0, 45, "T3"),
    "UO-05": Window("thickness_variance_pct", 0, 15, "T3"),
    "UO-06": Window("pan_temp_c", 100, 130, "T3"),
    "UO-07": Window("floor_load_pct", 0, 60, "T1"),
    "UO-08": Window("floor_load_pct", 0, 55, "T1"),
    "UO-09": Window("oil_depth_mm", 6, 12, "T3"),
    "UO-10": Window("oil_to_food_mass_ratio", 6, 1000, "T1"),
    "UO-11": Window("floor_load_pct", 0, 60, "T1"),
    "UO-12": Window("thickness_mm", 38, 500, "T3"),
    "UO-13": Window("rack_distance_cm", 5, 15, "T3"),
    "UO-14": Window("submerged_pct", 50, 75, "T4"),
    "UO-15": Window("liquid_temp_c", 80, 99, "T4"),
    "UO-16": Window("bath_variation_c", 0, 0.12, "W3"),
    "UO-17": Window("layers", 1, 1, "T1"),
    "UO-18": Window("water_to_food_mass_ratio", 6, 1000, "T1"),
    "UO-19": Window("pan_temp_c", 137, 177, "T3"),
    "UO-20": Window("fraction_retained", 0.25, 0.70, "R2"),
    "UO-21": Window("bloom_seconds", 15, 90, "C1"),
    "UO-22": Window("mix_temp_c", 18, 23, "R3"),
    "UO-23": Window("hold_temp_c", 57.2, 60, "C3"),
    "UO-24": Window("mount_temp_c", 71, 85, "C3"),
    "UO-25": Window("slurry_starch_pct", 1.5, 3, "R1"),
    "UO-26": Window("tempered_mix_c", 54, 63, "C3"),
    "UO-27": Window("rest_minutes", 3, 720, "T4"),
    "UO-28": Window("finish_temp_c", 0, 71, "C4"),
    "UO-29": Window("blend_seconds", 60, 120, "R1"),
    "UO-30": Window("endpoint_ph", 0, 4.6, "W3"),
}

NAMES = {
    "UO-01": "Dry-Brine",
    "UO-02": "Wet-Brine",
    "UO-03": "Cure",
    "UO-04": "Velveting / Alkaline Pre-Treatment",
    "UO-05": "Precision Geometric Prep & Uniformity Sizing",
    "UO-06": "Sweat",
    "UO-07": "Sauté",
    "UO-08": "Sear",
    "UO-09": "Shallow / Pan Fry",
    "UO-10": "Deep Fry",
    "UO-11": "Roast",
    "UO-12": "Reverse-Sear / Low-Temp Equilibrium Roast",
    "UO-13": "Broil / Salamander Char",
    "UO-14": "Braise / Stew",
    "UO-15": "Simmer / Poach",
    "UO-16": "Sous-Vide Equilibrium & Pasteurization",
    "UO-17": "Steam",
    "UO-18": "Blanch & Shock",
    "UO-19": "Deglaze",
    "UO-20": "Reduce",
    "UO-21": "Bloom / Temper Aromatics",
    "UO-22": "Cold Emulsification",
    "UO-23": "Warm Emulsification",
    "UO-24": "Mount / Monter au Beurre",
    "UO-25": "Roux / Starch Slurry Thickening",
    "UO-26": "Temper Dairy & Egg Matrices",
    "UO-27": "Rest, Carryover & Thermal Equilibration",
    "UO-28": "Acid-Finish & Volatile Top-Note Deployment",
    "UO-29": "Purée, Homogenize & Pass",
    "UO-30": "Quick-Pickle & Lacto-Fermentation",
}
