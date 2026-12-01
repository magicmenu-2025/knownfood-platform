import json
import re
from datetime import date
from io import BytesIO
from pathlib import Path

from packages.core.enums import AllergenCode, IdentifierType, ItemDomain, LicenseTier, PricingUOM
from packages.core.models.base import JSONDict
from packages.core.parsers.pack_size import MASS, VOLUME
from packages.core.schemas.catalog import ProductIdentifierDTO
from packages.core.schemas.profiles import Nutrients, Serving
from services.pipelines.enrichment.normalize_silver import RawProduct

from .source import Bronze, archive, fetch, rows
from .usda_fdc import gtin_identifiers

URL = "https://foodbuyingguide.fns.usda.gov/"


def parse(row: JSONDict, bronze: Bronze) -> RawProduct:
    brand = row.get("brand")
    ids = gtin_identifiers(row.get("gtin"))
    if row.get("cn_number"):
        ids.append(
            ProductIdentifierDTO(
                identifier_type=IdentifierType.USDA_CN_NUM,
                identifier_value=str(row["cn_number"]),
                namespace="USDA",
            )
        )
    if row.get("mfr_num") and brand:
        ids.append(
            ProductIdentifierDTO(
                identifier_type=IdentifierType.MFR_ITEM_NUM,
                identifier_value=str(row["mfr_num"]).strip().upper(),
                namespace=brand.casefold().strip(),
            )
        )
    return RawProduct(
        name=row["description"],
        brand=brand,
        identifiers=ids,
        category=row.get("category", "other"),
        retail=False,
        foodservice=True,
        evidence=bronze,
        excerpt=row,
        pack=row.get("pack_size", ""),
        storage=row.get("storage"),
        ingredients=row.get("ingredients"),
        allergens={AllergenCode(key): value for key, value in row.get("allergens", {}).items()},
        serving=Serving.model_validate(row["serving"]) if row.get("serving") else None,
        servings_per_inner=row.get("servings_per_purchase_unit"),
        servings_per_case=row.get("servings_per_case"),
        serving_mass_g=row.get("serving_mass_g"),
        per_serving=Nutrients.model_validate(row.get("nutrients", {})),
        item_domain=ItemDomain(row["item_domain"]) if row.get("item_domain") else None,
        pricing_uom=PricingUOM(row["pricing_uom"]) if row.get("pricing_uom") else None,
        description=row.get("short_description"),
        brand_aliases=row.get("brand_aliases", []),
    )


def _xlsx(payload: bytes) -> list[JSONDict]:
    from openpyxl import load_workbook

    workbook = load_workbook(BytesIO(payload), read_only=True, data_only=True)
    result: list[JSONDict] = []
    recognized = False
    try:
        for sheet in workbook:
            values = iter(sheet.values)
            labels = next(values, ())
            if "CN #" not in labels and "Food As Purchased (AP)" not in labels:
                continue
            recognized = True
            for cells in values:
                row = {
                    label: value.isoformat() if isinstance(value, date) else value
                    for label, value in zip(labels, cells, strict=False)
                    if isinstance(label, str) and not label.startswith("(Do Not Modify)")
                }
                if row.get("CN #") and row.get("Product Description"):
                    code = str(row["CN #"]).zfill(6)
                    label = row.get("Serving Size") or ""
                    result.append(
                        {
                            "cn_number": code,
                            "description": row["Product Description"],
                            "brand": row.get("Company Name"),
                            "category": "child nutrition",
                            "serving": _serving(label),
                            "workbook_row": row,
                        }
                    )
                elif row.get("Food As Purchased (AP)") and row.get("Purchase Unit"):
                    label = str(row.get("Serving Size per Meal Contribution") or "").strip()
                    purchase = str(row["Purchase Unit"]).strip()
                    count = row.get("Servings per Purchase Unit, Edible Portion (EP)")
                    result.append(
                        {
                            "description": f"{row['Food As Purchased (AP)']} — {purchase} — {label}".strip(
                                " —"
                            ),
                            "category": row.get("Meal Category") or "food buying guide",
                            "pack_size": _purchase_pack(purchase),
                            "servings_per_purchase_unit": float(count)
                            if isinstance(count, (int, float)) and count > 0
                            else None,
                            "serving": _serving(label),
                            "workbook_row": row,
                        }
                    )
    finally:
        workbook.close()
    if not recognized:
        raise ValueError("Expected a USDA CN verification or Food Buying Guide yield workbook")
    return result


def _purchase_pack(value: str) -> str:
    can = re.search(r"(?<!\w)(?:no\.?|#)\s*(\d+)\s+can\b", value, re.I)
    if can:
        return f"#{can[1]} CN"
    if value.casefold() == "pound":
        return "1 LB"
    return value


def _serving(label: str) -> JSONDict | None:
    # A recipe credit (oz equivalent) and a physical label serving have distinct meanings.
    match = re.search(
        r"(?<![\d/.])(\d+\s+\d+/\d+|\d+/\d+|\d*\.\d+|\d+)\s*(oz|lb|grams?|g|ml|cups?)\b(?!\.?\s*(?:eq|equiv))",
        label,
        re.I,
    )
    if match is None:
        return None
    from fractions import Fraction

    try:
        quantity = float(sum(Fraction(part) for part in match[1].split()))
    except ZeroDivisionError:
        return None
    if quantity <= 0:
        return None
    unit = match[2].lower()
    if unit in {"oz", "lb"}:
        return {"quantity": quantity * MASS[unit], "unit": "g"}
    if unit.startswith("cup"):
        return {"quantity": quantity * VOLUME["qt"] / 4, "unit": "ml"}
    return {"quantity": quantity, "unit": "ml" if unit == "ml" else "g"}


def ingest(path: Path | None = None, *, url: str = URL) -> list[RawProduct]:
    if path is None and url == URL:
        raise ValueError("Supply a USDA CN verification or FBG workbook URL, or a replay file")
    payload = fetch(url, path)
    workbook = payload.startswith(b"PK")
    records = _xlsx(payload) if workbook else rows(json.loads(payload), "items", "results")
    bronze = archive(
        payload,
        "usda_cn",
        url,
        LicenseTier.PUBLIC_DOMAIN_US_GOV,
        extension="xlsx" if workbook else "json",
    )
    return [parse(row, bronze) for row in records]
