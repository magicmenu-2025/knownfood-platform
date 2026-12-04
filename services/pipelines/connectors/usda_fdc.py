import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from packages.core.enums import IdentifierType
from packages.core.models.base import JSONDict
from packages.core.parsers.fdc_nutrition import serving_unit, source_nutrients
from packages.core.schemas.catalog import ProductIdentifierDTO
from packages.core.schemas.profiles import Nutrients, Serving
from services.pipelines.enrichment.normalize_silver import RawProduct

from .bulk import archived_file, json_items
from .source import Bronze

URL = "https://api.nal.usda.gov/fdc/v1/foods"


def gtin_identifiers(value: Any, *, check_digit: bool = False) -> list[ProductIdentifierDTO]:
    gtin = str(value or "").strip()
    if not gtin.isascii() or not gtin.isdigit() or len(gtin) not in {8, 12, 13, 14}:
        return []
    digits = list(map(int, reversed(gtin)))
    if check_digit and (
        not any(digits) or sum(n * (3 if i % 2 else 1) for i, n in enumerate(digits)) % 10
    ):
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
    identifiers = gtin_identifiers(row.get("gtinUpc"), check_digit=True)
    identifiers.append(
        ProductIdentifierDTO(
            identifier_type=IdentifierType.USDA_FDC_ID,
            identifier_value=str(row["fdcId"]),
            namespace="USDA",
        )
    )
    nutrients: dict[str, dict[str, float]] = {"per_serving": {}, "per_100g": {}}
    for basis, key, value, _, _ in source_nutrients(row):
        nutrients[basis][key] = value
    size, unit = row.get("servingSize"), serving_unit(row)
    serving = (
        Serving.model_validate({"quantity": size, "unit": unit})
        if size and unit in {"g", "ml", "ea"}
        else None
    )
    category = row.get("brandedFoodCategory") or row.get("foodCategory") or "other"
    if isinstance(category, dict):
        category = category.get("description") or "other"
    channels = set(row.get("tradeChannels") or [])
    return RawProduct(
        name=row["description"],
        brand=row.get("brandName") or row.get("brandOwner"),
        identifiers=identifiers,
        category=category,
        retail=bool(
            channels & {"GROCERY", "CONVENIENCE", "DRUG", "MASS_MERCHANDISING", "SPECIALTY_RETAIL"}
        ),
        foodservice=bool(channels & {"FOOD_SERVICE", "CHILD_NUTRITION_FOOD_PROGRAMS"}),
        evidence=bronze,
        excerpt=row,
        pack=row.get("packageWeight") or "",
        ingredients=row.get("ingredients"),
        serving=serving,
        per_serving=Nutrients.model_validate(nutrients["per_serving"]),
        per_100g=Nutrients.model_validate(nutrients["per_100g"]),
    )


def ingest(
    path: Path | None = None, *, ids: list[int] | None = None, url: str = URL
) -> Iterator[RawProduct]:
    if path is None and url == URL and not ids:
        raise ValueError("Supply FoodData Central IDs or a bulk JSON URL")
    params: dict[str, str | int] | None = (
        {"api_key": os.environ["FDC_API_KEY"]} if path is None and url == URL else None
    )
    single = path is None and url == URL and ids is not None and len(ids) == 1
    if single and ids:
        url = f"{URL.removesuffix('/foods')}/food/{ids[0]}"
    roots = {"BrandedFoods", "FoundationFoods", "SRLegacyFoods", "SurveyFoods", "foods"}
    with archived_file(
        "usda_fdc",
        url,
        path,
        params=params,
        method="POST" if ids and path is None and not single else "GET",
        body={"fdcIds": ids} if ids and path is None and not single else None,
    ) as (bronze, spool):
        if bronze.key.endswith(".zip"):
            with ZipFile(spool) as archive:
                names = [n for n in archive.namelist() if n.lower().endswith(".json")]
                if len(names) != 1:
                    raise ValueError("Expected one FDC bulk JSON member")
                with archive.open(names[0]) as member:
                    for row in json_items(member, roots, "fdcId"):
                        yield parse(row, bronze)
        else:
            with spool.open("rb") as stream:
                for row in json_items(stream, roots, "fdcId"):
                    yield parse(row, bronze)
