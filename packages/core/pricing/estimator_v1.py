from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from packages.core.enums import Channel, PricingUOM
from packages.core.parsers.pack_size import MASS, PackSize
from packages.core.schemas import PriceEstimateDTO
from packages.core.schemas.profiles import Contract

D = Decimal


class PriceBaseline(Contract):
    category: str
    source: Literal["USDA_AMS", "BLS", "PUBLIC_BID"]
    series: str
    source_url: str
    as_of_date: date
    unit: Literal["lb", "ml", "ea"]
    dollars_per_unit: Decimal = Field(gt=0)
    index_ratio: Decimal = Field(default=D(1), gt=0)
    synthetic: bool = False
    region: str = "US"
    channel: Channel | None = None
    anchor_source_url: str | None = None
    anchor_index: Decimal | None = Field(default=None, gt=0)
    anchor_date: date | None = None


def estimate_price(
    category: str,
    pack: PackSize,
    channel: Channel,
    baselines: list[PriceBaseline],
    as_of: date,
    region: str = "US",
) -> PriceEstimateDTO | None:
    quantities = {
        "lb": pack.total_mass_g / MASS["lb"] if pack.total_mass_g else None,
        "ml": pack.total_volume_ml,
        "ea": (pack.case_count or 0) * (pack.inner_unit_qty or 0)
        if pack.inner_unit_uom == "ea" and not pack.container_size
        else None,
    }
    eligible = [
        row
        for row in baselines
        if row.category.casefold() == category.casefold()
        and row.region == region
        and row.channel in (None, channel)
        and row.as_of_date <= as_of
        and quantities[row.unit]
    ]
    if not eligible:
        return None
    row = max(eligible, key=lambda x: (x.as_of_date, x.anchor_index is None, x.source, x.series))
    quantity = D(str(quantities[row.unit]))
    units = pack.case_count or 1
    scale = (
        D(1)
        if channel == Channel.RETAIL or row.source == "PUBLIC_BID"
        else max(D("0.72"), D(1) - D("0.025") * (units - 1))
    )
    base = row.dollars_per_unit * row.index_ratio * scale
    uom = pack.pricing_uom or (
        PricingUOM.CS if channel == Channel.FOODSERVICE_BROADLINE else PricingUOM.EA
    )
    if uom == PricingUOM.LB and row.unit != "lb":
        return None
    mid = base * (
        D(1) if uom == PricingUOM.LB else quantity / units if uom == PricingUOM.EA else quantity
    )
    width = D("0.35") if pack.is_catch_weight else D("0.22")
    return PriceEstimateDTO(
        channel=channel,
        pricing_uom=uom,
        region_code=region,
        price_low=(mid * (1 - width)).quantize(D("0.01")),
        price_mid=mid.quantize(D("0.01")),
        price_high=(mid * (1 + width)).quantize(D("0.01")),
        normalized_unit_price_mid=base.quantize(D("0.000001")),
        normalized_uom=row.unit,
        confidence_score=0.35 if pack.is_catch_weight or row.synthetic else 0.55,
        methodology_version="tier1-v1",
        as_of_date=as_of,
        drivers_jsonb={
            **row.model_dump(mode="json"),
            "bulk_factor": str(scale),
            "case_units": units,
        },
    )
