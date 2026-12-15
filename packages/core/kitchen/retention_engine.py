"""USDA true retention multiplies nutrient mass before cooked concentration is calculated."""

import csv
from collections import defaultdict
from functools import cache

from .yield_calculator import DATA

SOURCE = "https://ndownloader.figshare.com/files/44488754"
NUTRIENTS = {
    "301": "calcium_mg",
    "303": "iron_mg",
    "304": "magnesium_mg",
    "305": "phosphorus_mg",
    "306": "potassium_mg",
    "307": "sodium_mg",
    "309": "zinc_mg",
    "312": "copper_mg",
    "401": "vitamin_c_mg",
    "404": "thiamine_mg",
    "405": "riboflavin_mg",
    "406": "niacin_mg",
    "415": "vitamin_b6_mg",
    "417": "folate_total_ug",
    "431": "folic_acid_ug",
    "432": "food_folate_ug",
    "421": "choline_mg",
    "418": "vitamin_b12_ug",
    "318": "vitamin_a_iu",
    "221": "alcohol_g",
}


@cache
def factors() -> dict[str, dict[str, float]]:
    rows: dict[str, dict[str, float]] = defaultdict(dict)
    with (DATA / "usda-retention-r6.csv").open(encoding="cp1252", newline="") as f:
        for row in csv.DictReader(f):
            key = NUTRIENTS.get(row["Nutr_No"])
            # Some USDA alcohol-preparation rows contain a date instead of a factor.
            # Ignore these unmeasured pairs.
            if key and row["Retn_Factor"].strip().isdecimal():
                rows[row["Retn_Code"]][key] = float(row["Retn_Factor"]) / 100
    return rows


def retained(
    key: str, amount: float | None, code: str | None, evaporation_only: bool
) -> tuple[float | None, str]:
    factor = factors().get(code or "", {}).get(key)
    if evaporation_only and key in {
        "sodium_mg",
        "oxalate_mg",
        "gluten_mg",
        "potassium_mg",
        "phosphorus_mg",
        "calcium_mg",
        "total_fat_g",
        "total_carb_g",
        "protein_g",
        "energy_kcal",
    }:
        factor = 1.0
    return (
        amount * factor if amount is not None and factor is not None else None,
        f"{key}: {amount} × {factor} ({'evaporation' if evaporation_only else 'USDA R6 ' + str(code)})",
    )
