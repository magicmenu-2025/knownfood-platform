import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from packages.core.models import ProductIdentifier, RecallEvent, RecallProduct
from packages.core.models.base import JSONDict
from packages.core.parsers.allergen_engine import mentions
from services.pipelines.enrichment.normalize_silver import evidence_for

from .source import Bronze, load, rows
from .usda_fdc import gtin_identifiers

URL = "https://api.fda.gov/food/enforcement.json"
UPC = re.compile(r"(?<!\d)(?:\d{14}|\d{13}|\d{12}|\d{8})(?!\d)")


@dataclass
class Recall:
    bronze: Bronze
    row: JSONDict
    allergens: list[str]
    upcs: list[str]
    brands: list[str]


def ingest(path: Path | None = None, *, url: str = URL, pages: int = 1) -> list[Recall]:
    result = []
    for page in range(1 if path else pages):
        bronze, payload = load(
            "openfda_recalls",
            url,
            path,
            params={"limit": 100, "skip": page * 100, "sort": "report_date:desc"},
        )
        for row in rows(payload, "results"):
            details = " ".join(
                str(row.get(k, "")) for k in ("product_description", "code_info", "upc")
            )
            reason = row.get("reason_for_recall", "")
            # Only reasons indicating undeclared allergens are eligible.
            lexical = re.search(r"undeclar|unlabel|not (?:listed|declared)|mislabel", reason, re.I)
            assets = row.get("openfda") or {}
            brands = assets.get("brand_name") or row.get("brands") or []
            result.append(
                Recall(
                    bronze,
                    row,
                    sorted(mentions(reason)) if lexical else [],
                    sorted(set(UPC.findall(details))),
                    list(brands) if isinstance(brands, list) else [brands],
                )
            )
    return result


def publish(db: Session, recall: Recall) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(846301)"))
    row = recall.row
    evidence = evidence_for(db, recall.bronze, row)
    stamp = row.get("report_date")
    report_date = datetime.strptime(stamp, "%Y%m%d").date() if stamp else None
    record = db.scalar(select(RecallEvent).where(RecallEvent.recall_number == row["recall_number"]))
    details = dict(
        classification=row.get("classification"),
        status=row.get("status"),
        reason_for_recall=row.get("reason_for_recall"),
        report_date=report_date,
        evidence_id=evidence,
        raw_record={
            **row,
            "undeclared_allergens": recall.allergens,
            "affected_upcs": recall.upcs,
            "affected_brands": recall.brands,
        },
    )
    if record is None:
        record = RecallEvent(recall_number=row["recall_number"], **details)
        db.add(record)
        db.flush()
    else:
        if record.report_date and report_date and report_date < record.report_date:
            return
        for key, value in details.items():
            setattr(record, key, value)
    products: set[UUID] = set()
    for upc in recall.upcs:
        for identifier in gtin_identifiers(upc):
            products.update(
                db.scalars(
                    select(ProductIdentifier.product_id).where(
                        ProductIdentifier.identifier_type == identifier.identifier_type,
                        ProductIdentifier.identifier_value == identifier.identifier_value,
                        ProductIdentifier.namespace == identifier.namespace,
                    )
                )
            )
    for product in products:
        if db.get(RecallProduct, (record.id, product)) is None:
            db.add(RecallProduct(recall_id=record.id, product_id=product))
    db.flush()
