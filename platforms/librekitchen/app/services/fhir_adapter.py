"""Import only mapped, coded constraints. Patient and narrative fields are never copied."""

import math
import re

from app.db.models import Json
from app.services.constraint_merger import Rules, merge_rules
from app.services.dag_service import fail
from openfood_schemas.persona import Allergen, CulturalLaw

SNOMED = "http://snomed.info/sct"
DIET = "http://terminology.hl7.org/CodeSystem/diet"
IDDSI_SYSTEMS = {
    "https://iddsi.org",
    "http://iddsi.org",
    "https://www.iddsi.org",
    "https://iddsi.org/framework",
    "urn:iddsi",
}
DIETS = {
    "160670007": "fimc-diabetic-friendly",
    "33489005": "fimc-renal-eskd",
    "386619000": "fimc-heart-healthy",
}
EXCLUDES = {
    (SNOMED, "227493005"): "tree_nuts",
    (DIET, "dairy-free"): "milk",
    (DIET, "gluten-free"): "gluten",
    (DIET, "nut-free"): "tree_nuts",
}


def codes(concept: Json) -> list[tuple[str, str]]:
    return [
        (c["system"].rstrip("/"), c["code"])
        for c in concept.get("coding", [])
        if isinstance(c.get("system"), str) and isinstance(c.get("code"), str)
    ]


def parse_nutrition_order(order: Json) -> tuple[list[str], Rules, list[str]]:
    try:
        return _parse(order)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as error:
        raise fail(422, "INVALID_NUTRITION_ORDER") from error


def _parse(order: Json) -> tuple[list[str], Rules, list[str]]:
    if order.get("resourceType") != "NutritionOrder" or order.get("status", "active") not in {
        "active",
        "draft",
    }:
        raise ValueError
    if any(order.get(k) for k in ("enteralFormula", "supplement", "allergyIntolerance")):
        raise fail(422, "UNSUPPORTED_NUTRITION_ORDER")
    oral = order.get("oralDiet", {})
    links: set[str] = set()
    overlays: list[Rules] = []
    for kind in oral.get("type", []):
        slugs = {DIETS[code] for system, code in codes(kind) if system == SNOMED and code in DIETS}
        slugs.update(
            code
            for system, code in codes(kind)
            if system == "urn:librekitchen:diet"
            and code
            in {
                "fimc-heart-healthy",
                "flourishing-gut-diversity",
                "flourishing-anti-inflammatory",
            }
        )
        if not slugs:
            raise fail(422, "UNMAPPED_DIET_TYPE")
        links.update(f"lk:diet:{slug}@1.0.0" for slug in slugs)
    for nutrient in oral.get("nutrient", []):
        amount = nutrient["amount"]
        unit = amount.get("code", amount.get("unit"))
        if (
            amount.get("system", "http://unitsofmeasure.org") != "http://unitsofmeasure.org"
            or amount.get("comparator", "<=") != "<="
            or unit not in {"mg", "g"}
        ):
            raise ValueError
        value = amount["value"]
        if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
            raise ValueError
        modifiers = codes(nutrient["modifier"])
        if (SNOMED, "39972003") in modifiers:
            mg = value * (1000 if unit == "g" else 1)
            # The M3 2 g/day order has an explicit 700 mg meal allocation.
            meal = 700 if mg == 2000 else mg / 3
            overlays.append(
                Rules.model_validate(
                    {
                        "per_meal_nutrient_envelope": {"sodium_mg": {"maximum": meal}},
                        "daily_nutrient_envelope": {"sodium_mg": {"maximum": mg}},
                    }
                )
            )
        elif (SNOMED, "2331003") in modifiers:
            overlays.append(
                Rules.model_validate(
                    {
                        "per_meal_nutrient_envelope": {
                            "carbs_g": {"maximum": value if unit == "g" else value / 1000}
                        }
                    }
                )
            )
        else:
            raise fail(422, "UNMAPPED_NUTRIENT")
    for field, axis in (("texture", "food_level"), ("fluidConsistencyType", "drink_level")):
        for item in oral.get(field, []):
            concept = item["modifier"] if field == "texture" else item
            matched = False
            for system, code in codes(concept):
                if system.lower() not in IDDSI_SYSTEMS:
                    continue
                match = re.fullmatch(
                    r"(?:iddsi[- ]?(?:level[- ]?)?|l|sb|mm|pu|li|rg|tn|st|mt|mo|ex)?([0-7])",
                    code.lower(),
                )
                if match or code.lower() in {"ec7", "regular_easy_to_chew"}:
                    level = int(match[1]) if match else "regular_easy_to_chew"
                    overlays.append(Rules.model_validate({"iddsi": {axis: level}}))
                    matched = True
            if not matched:
                raise fail(422, "UNMAPPED_IDDSI_LEVEL")
    for field in ("foodPreferenceModifier", "excludeFoodModifier"):
        for item in order.get(field, []):
            matched = False
            for system, code in codes(item):
                if system == DIET and code.upper() in CulturalLaw._value2member_map_:
                    overlays.append(Rules(dietary_laws=[CulturalLaw(code.upper())]))
                elif (system, code) in EXCLUDES or (
                    system == "urn:librekitchen:allergen" and code in Allergen._value2member_map_
                ):
                    overlays.append(
                        Rules.model_validate(
                            {
                                "allergies": [
                                    {
                                        "allergen": EXCLUDES.get((system, code), code),
                                        "cross_contact_zero": True,
                                    }
                                ]
                            }
                        )
                    )
                else:
                    continue
                matched = True
            if not matched:
                raise fail(422, "UNMAPPED_FOOD_MODIFIER")
    identifier = order.get("id", "")
    refs = (
        [f"NutritionOrder/{identifier}"] if re.fullmatch(r"[A-Za-z0-9.-]{1,64}", identifier) else []
    )
    merged = merge_rules([("order", rules) for rules in overlays])
    return (
        sorted(links),
        Rules.model_validate(merged.model_dump(include=set(Rules.model_fields))),
        refs,
    )
