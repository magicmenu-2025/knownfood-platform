"""Rebuild modeled bands from current formulations, committing by product UUID keyset."""

import json
from collections.abc import Iterable
from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from packages.core.enums import Channel, PricingUOM
from packages.core.models import CanonicalProduct, PriceEstimate, ProductFormulation
from packages.core.parsers.pack_size import PackSize, parse_pack_size
from packages.core.pricing.estimator_v1 import PriceBaseline, estimate_price
from packages.core.schemas import PriceEstimateDTO

PriceKey = tuple[UUID, Channel, str, PricingUOM]


def daily_estimates(
    db: Session, product_ids: Iterable[UUID], as_of: date
) -> dict[PriceKey, PriceEstimateDTO]:
    p = PriceEstimate
    key = (p.product_id, p.channel, p.region_code, p.pricing_uom)
    query = (
        select(p)
        .where(p.product_id.in_(product_ids), p.as_of_date == as_of)
        .distinct(*key)
        .order_by(*key, p.recorded_at.desc(), p.id.desc())
    )
    return {
        (r.product_id, r.channel, r.region_code, r.pricing_uom): PriceEstimateDTO.model_validate(r)
        for r in db.scalars(query)
    }


def write_prices(
    db: Session,
    product: CanonicalProduct,
    category: str,
    pack: PackSize,
    baselines: list[PriceBaseline],
    as_of: date,
    existing: dict[PriceKey, PriceEstimateDTO],
) -> int:
    written = 0
    for channel, active in (
        (Channel.RETAIL, product.is_retail),
        (Channel.FOODSERVICE_BROADLINE, product.is_foodservice),
    ):
        if not active:
            continue
        for region in {b.region for b in baselines if b.category.casefold() == category.casefold()}:
            band = estimate_price(category, pack, channel, baselines, as_of, region)
            if band is None:
                continue
            key = (product.id, channel, region, band.pricing_uom)
            if existing.get(key) != band:
                db.add(
                    PriceEstimate(
                        product_id=product.id, recorded_at=datetime.now(UTC), **band.model_dump()
                    )
                )
                product.updated_at = datetime.now(UTC)
                existing[key] = band
                written += 1
    return written


def reprice_all(
    db: Session, baselines: list[PriceBaseline], as_of: date, batch_size: int = 2500
) -> int:
    if not 1 <= batch_size <= 2500:
        raise ValueError("Repricing batches must have 1–2500 products")
    if not baselines:
        raise ValueError("No published price observations")
    cursor: UUID | None = None
    processed = written = 0
    while True:
        with db.begin():
            db.execute(text("SELECT pg_advisory_xact_lock(846301)"))
            p, f = CanonicalProduct, ProductFormulation
            query = (
                select(p, f.packaging_hierarchy_jsonb)
                .outerjoin(f, (f.product_id == p.id) & f.is_current)
                .where(p.status == "active")
                .order_by(p.id)
                .limit(batch_size)
            )
            if cursor is not None:
                query = query.where(p.id > cursor)
            rows = db.execute(query).all()
            if not rows:
                return written
            existing = daily_estimates(db, [row[0].id for row in rows], as_of)
            for product, hierarchy in rows:
                if hierarchy and product.category_path:
                    pack = parse_pack_size(
                        hierarchy.get("pack_string_raw") or "",
                        PricingUOM(hierarchy["pricing_uom"])
                        if hierarchy.get("pricing_uom")
                        else None,
                    )
                    written += write_prices(
                        db, product, product.category_path[-1], pack, baselines, as_of, existing
                    )
            cursor = rows[-1][0].id
            processed += len(rows)
        print(
            json.dumps(
                {"event": "reprice_batch", "processed": processed, "estimates_written": written}
            ),
            flush=True,
        )
