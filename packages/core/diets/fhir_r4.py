"""A constrained R4 oral NutritionOrder profile and R5 NutritionIntake export."""

from datetime import datetime
from math import isfinite
from typing import Any

from packages.core.diets.evaluator import allergen_name
from packages.core.models.base import JSONDict
from packages.core.schemas.profiles import Contract

SCT = "http://snomed.info/sct"
UCUM = "http://unitsofmeasure.org"
LOINC = "http://loinc.org"
KDP = "https://knowing.food/fhir/CodeSystem/diet-protocol"
KAS = "https://knowing.food/fhir/CodeSystem/allergen"
BOUND = "https://knowing.food/fhir/StructureDefinition/diet-bound"
SNOMED = {
    "1151000175103": "dash-standard",
    "182955009": "low-carb-lchf",
    # SNOMED CT IDDSI concepts in HL7's diet-type expansion, 2026 ballot 4.
    "1259967009": "iddsi-level-0-thin",
    "1255828007": "iddsi-level-1-slightly-thick",
    "1255822008": "iddsi-level-2-mildly-thick",
    "1255824009": "iddsi-level-3-moderately-thick",
    "1255821001": "iddsi-level-3-liquidized",
    "1255820000": "iddsi-level-4-extremely-thick",
    "1255825005": "iddsi-level-4-pureed",
    "1255823003": "iddsi-level-5-minced-moist",
    "1255829004": "iddsi-level-6-soft-bite-sized",
    "1255818003": "iddsi-level-7-easy-to-chew",
}
ANALYTES = {"9092-8": ("sodium_mg", "mg"), "9007-6": ("fluid_ml", "mL")}


class OrderFields(Contract):
    protocol_slugs: list[str]
    allergen_kas_codes: list[str]
    order_bounds: list[JSONDict]
    patient_reference: str
    date_time: str


def concept(system: str, code: str) -> JSONDict:
    return {"coding": [{"system": system, "code": code}]}


def patient_reference(value: Any) -> str:
    if not isinstance(value, str) or not value.startswith("Patient/") or not value[8:]:
        raise ValueError("A patient reference is required")
    return value


def parse_fhir_nutrition_order(order: JSONDict) -> OrderFields:
    if (
        order.get("resourceType") != "NutritionOrder"
        or order.get("status") not in {"active", "draft"}
        or order.get("intent") not in {"order", "proposal", "plan"}
    ):
        raise ValueError("Expected an active or draft oral R4 NutritionOrder")

    def has_unsupported_modifier(value: Any) -> bool:
        if isinstance(value, list):
            return any(has_unsupported_modifier(v) for v in value)
        if isinstance(value, dict):
            return "modifierExtension" in value or any(
                has_unsupported_modifier(v) for v in value.values()
            )
        return False

    if has_unsupported_modifier(order):
        raise ValueError("Order includes an unsupported modifier")
    if set(order) - {
        "resourceType",
        "status",
        "intent",
        "patient",
        "dateTime",
        "oralDiet",
        "excludeFoodModifier",
        "id",
        "meta",
        "orderer",
        "identifier",
        "text",
    }:
        raise ValueError("Order contains unsupported restrictions or instructions")
    patient = patient_reference(order.get("patient", {}).get("reference"))
    date = order.get("dateTime")
    if not isinstance(date, str) or datetime.fromisoformat(date).tzinfo is None:
        raise ValueError("An order timestamp with timezone is required")
    oral = order.get("oralDiet", {})
    if not isinstance(oral, dict) or set(oral) - {
        "type",
        "texture",
        "nutrient",
        "fluidConsistencyType",
    }:
        raise ValueError("Unsupported oral diet fields")

    def mapped(item: JSONDict, allergen: bool = False) -> str:
        matches = set()
        for c in item.get("coding", []):
            system, code = c.get("system"), c.get("code")
            if allergen and system == KAS:
                matches.add(allergen_name(code))
            elif allergen and system == SCT and code == "256349002":
                matches.add("peanuts")
            elif not allergen and system == KDP:
                matches.add(code)
            elif not allergen and system == SCT and code in SNOMED:
                matches.add(SNOMED[code])
        if len(matches) != 1:
            raise ValueError("Unmapped or contradictory diet, texture or allergen coding")
        return str(matches.pop())

    slugs = [mapped(t) for t in oral.get("type", [])]
    slugs.extend(mapped(c) for c in oral.get("fluidConsistencyType", []))
    for texture in oral.get("texture", []):
        if set(texture) != {"modifier"}:
            raise ValueError("Food-specific texture requires clinical review")
        slugs.append(mapped(texture["modifier"]))
    bounds = []
    for nutrient in oral.get("nutrient", []):
        if set(nutrient) - {"modifier", "amount", "extension"}:
            raise ValueError("Unmapped nutrient restriction")
        codes = [
            c["code"]
            for c in nutrient.get("modifier", {}).get("coding", [])
            if c.get("system") == LOINC and c.get("code") in ANALYTES
        ]
        q = nutrient.get("amount", {})
        if len(codes) != 1 or q.get("system") != UCUM or "comparator" in q:
            raise ValueError("Unsupported R4 nutrient or SimpleQuantity")
        key, u = ANALYTES[codes[0]]
        if q.get("code") not in {u, u + "/d", u + "/(24.h)"}:
            raise ValueError("Unexpected nutrient unit")
        n = q.get("value")
        if isinstance(n, bool) or not isinstance(n, (int, float)) or not isfinite(n) or n < 0:
            raise ValueError("Invalid nutrient amount")
        # A SimpleQuantity is an exact amount. A profile extension specifies a floor or ceiling.
        ext = nutrient.get("extension", [])
        kind = "exact"
        if ext:
            if (
                len(ext) != 1
                or ext[0].get("url") != BOUND
                or ext[0].get("valueCode") not in {"min", "max", "max-exclusive"}
            ):
                raise ValueError("Unsupported nutrient bound extension")
            kind = ext[0]["valueCode"]
        bounds.append(
            dict(
                key=key,
                scope="PER_DAY",
                min=n if kind in ("min", "exact") else None,
                max=n if kind != "min" else None,
                exclusive=kind == "max-exclusive",
            )
        )
    return OrderFields(
        protocol_slugs=sorted(set(slugs)),
        allergen_kas_codes=[mapped(a, True) for a in order.get("excludeFoodModifier", [])],
        order_bounds=bounds,
        patient_reference=patient,
        date_time=date,
    )


def export_fhir_nutrition_order(stack: JSONDict, fields: OrderFields) -> JSONDict:
    if any(c.get("unresolved") or c.get("blocked") for c in stack.get("conflicts", [])):
        raise ValueError("Resolve clinical contraindications before exporting an order")
    types = []
    textures = []
    fluids = []
    reverse = {s: c for c, s in SNOMED.items()}
    for slug in stack["protocol_slugs"]:
        if slug == "fhir-order":
            continue
        item = concept(KDP, slug)
        if slug in reverse:
            item["coding"].append({"system": SCT, "code": reverse[slug]})
        if slug.startswith("iddsi-"):
            if slug.endswith(("-thick", "-thin")):
                fluids.append(item)
            else:
                textures.append({"modifier": item})
        else:
            types.append(item)
    nutrients = []
    for b in stack["bounds"]:
        match = next(((code, u) for code, (key, u) in ANALYTES.items() if key == b["key"]), None)
        if match and b["scope"] == "PER_DAY":
            code, u = match
            for side in ("min", "max"):
                if b[side] is not None:
                    nutrients.append(
                        {
                            "modifier": concept(LOINC, code),
                            "amount": {"system": UCUM, "code": u + "/d", "value": b[side]},
                            "extension": [
                                {
                                    "url": BOUND,
                                    "valueCode": "max-exclusive"
                                    if side == "max" and b.get("exclusive")
                                    else side,
                                }
                            ],
                        }
                    )
    oral = {
        k: v
        for k, v in {
            "type": types,
            "nutrient": nutrients,
            "texture": textures,
            "fluidConsistencyType": fluids,
        }.items()
        if v
    }
    out: JSONDict = {
        "resourceType": "NutritionOrder",
        "status": "draft",
        "intent": "proposal",
        "patient": {"reference": fields.patient_reference},
        "dateTime": fields.date_time,
        "oralDiet": oral,
    }
    if stack["allergen_kas_codes"]:
        out["excludeFoodModifier"] = [concept(KAS, k) for k in stack["allergen_kas_codes"]]
    tags = stack.get("coding_tags", [])
    if tags:
        out["meta"] = {"tag": tags}
    return out


def export_fhir_nutrition_intake(
    recipe_eval: JSONDict, consumed_fraction: float, patient: str, food: str
) -> JSONDict:
    if not 0 <= consumed_fraction <= 1 or not food.strip():
        raise ValueError("A food description and consumed fraction from zero to one are required")
    rec: JSONDict = {
        "resourceType": "NutritionIntake",
        "status": "completed",
        "subject": {"reference": patient_reference(patient)},
        "consumedItem": [
            {
                "type": {"text": "Food"},
                "nutritionProduct": {"concept": {"text": food}},
                "amount": {
                    "value": consumed_fraction * 100,
                    "system": UCUM,
                    "code": "%",
                    "unit": "percent of one serving",
                },
            }
        ],
    }
    labels = []
    for code, (key, unit) in ANALYTES.items():
        value = recipe_eval.get("cooked_nutrition", {}).get("per_serving", {}).get(key)
        if value is not None:
            if isinstance(value, bool) or not isfinite(value) or value < 0:
                raise ValueError("Invalid measured nutrient amount")
            labels.append(
                {
                    "nutrient": {"concept": concept(LOINC, code)},
                    "amount": {"system": UCUM, "code": unit, "value": value * consumed_fraction},
                }
            )
    if labels:
        rec["ingredientLabel"] = labels
    tags = recipe_eval.get("coding_tags", [])
    if tags:
        rec["meta"] = {"tag": tags}
    return rec
