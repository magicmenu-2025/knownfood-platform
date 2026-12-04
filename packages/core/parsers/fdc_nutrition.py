"""Identify the source fields used for USDA FoodData Central nutrient values."""

from collections.abc import Iterator

from packages.core.models.base import JSONDict

NUTRIENTS = {
    1003: ("protein_g", "g"),
    1004: ("fat_g", "g"),
    1005: ("carbs_g", "g"),
    1008: ("calories", "kcal"),
    1079: ("fiber_g", "g"),
    1093: ("sodium_mg", "mg"),
    1258: ("saturated_fat_g", "g"),
    1257: ("trans_fat_g", "g"),
    1253: ("cholesterol_mg", "mg"),
    2000: ("total_sugars_g", "g"),
    1063: ("total_sugars_g", "g"),
    1235: ("added_sugars_g", "g"),
    1092: ("potassium_mg", "mg"),
    1091: ("phosphorus_mg", "mg"),
    1087: ("calcium_mg", "mg"),
    1089: ("iron_mg", "mg"),
    1114: ("vitamin_d_mcg", "mcg"),
}
LABEL = {
    "calories": "calories",
    "protein": "protein_g",
    "carbohydrates": "carbs_g",
    "fat": "fat_g",
    "fiber": "fiber_g",
    "sodium": "sodium_mg",
    "saturatedFat": "saturated_fat_g",
    "transFat": "trans_fat_g",
    "cholesterol": "cholesterol_mg",
    "sugars": "total_sugars_g",
    "addedSugar": "added_sugars_g",
    "potassium": "potassium_mg",
    "phosphorus": "phosphorus_mg",
    "calcium": "calcium_mg",
    "iron": "iron_mg",
    "vitaminD": "vitamin_d_mcg",
}


def serving_unit(row: JSONDict) -> str:
    raw = str(row.get("servingSizeUnit") or "").strip().lower()
    return {"grm": "g", "gm": "g", "mlt": "ml"}.get(raw, raw)


def source_nutrients(row: JSONDict) -> Iterator[tuple[str, str, float, str, str | None]]:
    for field, entry in (row.get("labelNutrients") or {}).items():
        if field in LABEL and isinstance(entry, dict) and entry.get("value") is not None:
            yield "per_serving", LABEL[field], entry["value"], f"labelNutrients.{field}.value", None

    # USDA standardizes branded records to 100 g or 100 ml depending on the submitted unit.
    branded = row.get("dataType") == "Branded" or bool(row.get("gtinUpc"))
    if branded and serving_unit(row) != "g":
        return
    seen: set[str] = set()
    for i, entry in enumerate(row.get("foodNutrients") or []):
        nested = entry.get("nutrient") or {}
        spec = NUTRIENTS.get(nested.get("id") or entry.get("nutrientId"))
        if not spec:
            continue
        key, expected_unit = spec
        unit = str(nested.get("unitName") or entry.get("unitName") or expected_unit).lower()
        value_field = "amount" if "amount" in entry else "value"
        value = entry.get(value_field)
        if (
            value is None
            or key in seen
            or unit not in {expected_unit, "ug" if expected_unit == "mcg" else expected_unit}
        ):
            continue
        seen.add(key)
        derivation = (entry.get("foodNutrientDerivation") or {}).get("description")
        yield "per_100g", key, value, f"foodNutrients[{i}].{value_field}", derivation
