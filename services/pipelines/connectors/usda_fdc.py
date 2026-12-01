import os
from pathlib import Path
from typing import Any

from packages.core.enums import IdentifierType
from packages.core.models.base import JSONDict
from packages.core.schemas.catalog import ProductIdentifierDTO
from packages.core.schemas.profiles import Nutrients, Serving
from services.pipelines.enrichment.normalize_silver import RawProduct

from .source import Bronze, load, rows

URL = "https://api.nal.usda.gov/fdc/v1/foods"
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


def gtin_identifiers(value: Any) -> list[ProductIdentifierDTO]:
    gtin = str(value or "").strip()
    if not gtin.isascii() or not gtin.isdigit() or len(gtin) not in {8, 12, 13, 14}:
        return []
    ids = [
        ProductIdentifierDTO(
            identifier_type=IdentifierType.GTIN_14, identifier_value=gtin.zfill(14), namespace="GS1"
        )
    ]
    if len(gtin) == 12 or (len(gtin) == 14 and gtin.startswith("00")):
        ids.append(
            ProductIdentifierDTO(
                identifier_type=IdentifierType.GTIN_12_UPC,
                identifier_value=gtin[-12:],
                namespace="GS1",
            )
        )
    return ids


def parse(row: JSONDict, bronze: Bronze) -> RawProduct:
    identifiers = gtin_identifiers(row.get("gtinUpc"))
    identifiers.append(
        ProductIdentifierDTO(
            identifier_type=IdentifierType.USDA_FDC_ID,
            identifier_value=str(row["fdcId"]),
            namespace="USDA",
        )
    )
    numeric: dict[str, float] = {}
    for entry in row.get("foodNutrients", []):
        nested = entry.get("nutrient") or {}
        spec = NUTRIENTS.get(nested.get("id") or entry.get("nutrientId"))
        value = entry.get("amount", entry.get("value"))
        if (
            spec
            and value is not None
            and str(nested.get("unitName") or entry.get("unitName") or spec[1]).lower()
            in {spec[1], "ug" if spec[1] == "mcg" else spec[1]}
        ):
            numeric.setdefault(spec[0], value)
    labels = {
        LABEL[k]: v["value"]
        for k, v in row.get("labelNutrients", {}).items()
        if k in LABEL and isinstance(v, dict) and v.get("value") is not None
    }
    size, unit = row.get("servingSize"), str(row.get("servingSizeUnit", "")).lower()
    serving = (
        Serving.model_validate({"quantity": size, "unit": unit})
        if size and unit in {"g", "ml", "ea"}
        else None
    )
    category = row.get("brandedFoodCategory") or row.get("foodCategory") or "other"
    if isinstance(category, dict):
        category = category.get("description") or "other"
    return RawProduct(
        name=row["description"],
        brand=row.get("brandName") or row.get("brandOwner"),
        identifiers=identifiers,
        category=category,
        retail=bool(row.get("gtinUpc")),
        foodservice=False,
        evidence=bronze,
        excerpt=row,
        pack=row.get("packageWeight") or "",
        ingredients=row.get("ingredients"),
        serving=serving,
        per_serving=Nutrients.model_validate(labels),
        per_100g=Nutrients.model_validate(numeric),
    )


def ingest(
    path: Path | None = None, *, ids: list[int] | None = None, url: str = URL
) -> list[RawProduct]:
    if path is None and url == URL and not ids:
        raise ValueError("Supply FoodData Central IDs or a bulk JSON URL")
    params: dict[str, str | int] | None = (
        {"api_key": os.environ["FDC_API_KEY"]} if path is None and url == URL else None
    )
    single = path is None and url == URL and ids is not None and len(ids) == 1
    if single and ids:
        url = f"{URL.removesuffix('/foods')}/food/{ids[0]}"
    bronze, payload = load(
        "usda_fdc",
        url,
        path,
        params=params,
        method="POST" if ids and path is None and not single else "GET",
        body={"fdcIds": ids} if ids and path is None and not single else None,
        zipped_json=True,
    )
    return [
        parse(row, bronze)
        for row in rows(
            payload, "BrandedFoods", "FoundationFoods", "SRLegacyFoods", "SurveyFoods", "foods"
        )
    ]
