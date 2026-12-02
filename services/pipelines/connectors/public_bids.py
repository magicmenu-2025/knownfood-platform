"""Normalize comparable public award lines from an explicitly licensed government bid sheet."""

from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from openpyxl import load_workbook
from pydantic import Field, model_validator

from packages.core.enums import Channel, PricingUOM
from packages.core.models.base import JSONDict
from packages.core.parsers.pack_size import MASS, parse_pack_size
from packages.core.pricing.estimator_v1 import PriceBaseline
from packages.core.schemas.profiles import Contract

from .bulk import archived_file, csv_rows
from .source import Bronze


class BidFeed(Contract):
    url: str
    category: str = Field(min_length=1)
    # State/local publication alone does not establish public-domain rights.
    public_domain_basis: str = Field(min_length=1, pattern=r"\S")
    license_tier: Literal["PUBLIC_DOMAIN_US_GOV"]


class BidLine(Contract):
    brand: str
    mfr_num: str | None = None
    gtin: str | None = None
    description: str = Field(min_length=1)
    pack_size: str
    unit_price: Decimal = Field(gt=0)
    pricing_uom: PricingUOM
    region: str = Field(min_length=1)
    bid_date: date

    @model_validator(mode="after")
    def identified(self) -> "BidLine":
        if not (self.mfr_num or self.gtin):
            raise ValueError("A bid line requires a manufacturer number or GTIN")
        return self


def workbook_rows(path: Path) -> Iterator[JSONDict]:
    with path.open("rb") as stream:
        workbook = load_workbook(stream, read_only=True, data_only=True)
        try:
            for sheet in workbook:
                values = iter(sheet.values)
                labels = next(values, ())
                if "unit_price" in labels:
                    for row in values:
                        if any(v is not None for v in row):
                            yield dict(zip(labels, row, strict=False))
        finally:
            workbook.close()


def normalized_price(line: BidLine) -> tuple[Literal["ea", "ml", "lb"], Decimal] | None:
    if line.pricing_uom == PricingUOM.LB:
        return "lb", line.unit_price
    pack = parse_pack_size(line.pack_size)
    unit: Literal["ea", "ml", "lb"]
    if pack.total_mass_g:
        unit, quantity = "lb", pack.total_mass_g / MASS["lb"]
    elif pack.total_volume_ml:
        unit, quantity = "ml", pack.total_volume_ml
    elif pack.inner_unit_uom == "ea" and pack.inner_unit_qty and not pack.container_size:
        unit, quantity = "ea", (pack.case_count or 1) * pack.inner_unit_qty
    else:
        return None
    if line.pricing_uom == PricingUOM.EA:
        quantity /= pack.case_count or 1
    return unit, line.unit_price / Decimal(str(quantity))


def ingest(feed: BidFeed, path: Path | None = None) -> Iterator[tuple[Bronze, BidLine]]:
    with archived_file("public_bids", feed.url, path, public_bid=True) as (bronze, spool):
        records = workbook_rows(spool) if bronze.key.endswith(".xlsx") else csv_rows(spool)
        for row in records:
            data: dict[str, Any] = {k: v for k, v in row.items() if k in BidLine.model_fields}
            for field in ("gtin", "mfr_num"):
                if data.get(field) is not None:
                    data[field] = str(data[field]).strip() or None
            if isinstance(data.get("bid_date"), datetime):
                data["bid_date"] = data["bid_date"].date()
            yield bronze, BidLine.model_validate(data)


def calibrate(feed: BidFeed, path: Path | None = None) -> list[tuple[Bronze, PriceBaseline]]:
    # One accumulator per region/unit. Average comparable awards on the latest award date.
    groups: dict[tuple[str, Literal["ea", "ml", "lb"]], tuple[date, Decimal, int]] = {}
    source: Bronze | None = None
    for bronze, line in ingest(feed, path):
        source = bronze
        price = normalized_price(line)
        if price is None or line.bid_date > date.today():
            continue
        unit, value = price
        key = (line.region, unit)
        day, total, count = groups.get(key, (line.bid_date, Decimal(0), 0))
        if line.bid_date > day:
            day, total, count = line.bid_date, Decimal(0), 0
        if day == line.bid_date:
            groups[key] = day, total + value, count + 1
    if source is None:
        return []
    return [
        (
            source,
            PriceBaseline(
                category=feed.category,
                source="PUBLIC_BID",
                series=feed.url,
                source_url=source.source_url,
                as_of_date=day,
                unit=unit,
                dollars_per_unit=total / count,
                region=region,
                channel=Channel.FOODSERVICE_BROADLINE,
            ),
        )
        for (region, unit), (day, total, count) in groups.items()
    ]
