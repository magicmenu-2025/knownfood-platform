import hashlib
import json
import math
import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from zipfile import ZipFile

import boto3

from packages.core.enums import IdentifierType, LicenseTier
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
    anomaly_flags = []
    for basis, key, value, _, _ in source_nutrients(row):
        if not math.isfinite(value) or value < 0:
            anomaly_flags.append(f"{basis}.{key}: invalid source amount")
            continue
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
        source_anomalies=anomaly_flags,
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


def physics_archives() -> Iterator[tuple[str, Iterator[RawProduct]]]:
    """Replay the pinned federal archive with its original retrieval evidence."""
    root = Path(__file__).resolve().parents[2] / "physics"
    for filename, data_type, root_key in [
        ("ingredients.json", "Foundation", "FoundationFoods"),
        ("sr-ingredients.json", "SR Legacy", "SRLegacyFoods"),
    ]:
        manifest = json.loads((root / filename).read_bytes())
        selection = hashlib.sha256(",".join(sorted(manifest["foods"])).encode()).hexdigest()
        yield selection, replay_archive(manifest, data_type, root_key)


def replay_archive(manifest: JSONDict, data_type: str, root_key: str) -> Iterator[RawProduct]:
    bucket = os.environ["S3_BUCKET_BRONZE"]
    key = manifest["raw_s3_key"]
    checksum = manifest["archive_sha256"]
    s3 = boto3.client("s3")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "foundation.zip"
        s3.download_file(bucket, key, str(path))
        with path.open("rb") as raw:
            actual_checksum = hashlib.file_digest(raw, "sha256").hexdigest()
        if actual_checksum != checksum:
            raise ValueError("USDA archive checksum mismatch")
        bronze = Bronze(
            key,
            checksum,
            manifest["source_url"],
            datetime.fromisoformat(manifest["retrieved_at"]),
            "usda_fdc",
            LicenseTier.PUBLIC_DOMAIN_US_GOV,
        )
        with ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".json")]
            if len(names) != 1:
                raise ValueError("Expected one Foundation JSON file")
            with archive.open(names[0]) as member:
                found = set()
                for row in json_items(member, {root_key}, "fdcId"):
                    fdc_id = str(row["fdcId"])
                    if fdc_id not in manifest["foods"]:
                        continue
                    if row.get("dataType") != data_type or fdc_id in found:
                        raise ValueError("Unexpected USDA Food identity or data type")
                    found.add(fdc_id)
                    yield parse(row, bronze)
                if found != set(manifest["foods"]):
                    raise ValueError("Incomplete USDA Food archive")
