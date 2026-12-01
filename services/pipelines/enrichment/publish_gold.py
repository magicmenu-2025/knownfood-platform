import hashlib
import json
import re
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import any_, func, select, text
from sqlalchemy.orm import Session

from packages.core.enums import Channel, IdentifierType
from packages.core.models import (
    Brand,
    CanonicalProduct,
    PriceEstimate,
    ProductFormulation,
    ProductIdentifier,
)
from packages.core.models.base import JSONDict
from packages.core.parsers.pack_size import parse_pack_size
from packages.core.pricing.estimator_v1 import PriceBaseline, estimate_price

from .normalize_silver import RawProduct, add_assessments, add_composition, normalize_silver


def normalized(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", value.casefold()))


def pack_identity(raw: str) -> tuple[object, ...]:
    pack = parse_pack_size(raw)
    if pack.case_count is None:
        return (normalized(raw),)
    return (
        pack.case_count,
        pack.inner_unit_qty,
        pack.inner_unit_uom,
        pack.container_size,
        pack.is_catch_weight,
    )


def content_digest(payload: JSONDict) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def resolve_product(db: Session, raw: RawProduct, brand_id: UUID | None) -> CanonicalProduct | None:
    priorities = {
        IdentifierType.GTIN_14: 0,
        IdentifierType.GTIN_12_UPC: 1,
        IdentifierType.MFR_ITEM_NUM: 2,
    }
    found: list[UUID] = []
    for item in sorted(raw.identifiers, key=lambda x: priorities.get(x.identifier_type, 3)):
        target = db.scalar(
            select(ProductIdentifier.product_id).where(
                ProductIdentifier.identifier_type == item.identifier_type,
                ProductIdentifier.identifier_value == item.identifier_value,
                ProductIdentifier.namespace == item.namespace,
            )
        )
        if target is not None:
            found.append(target)
    if len(set(found)) > 1:
        raise ValueError("source identifiers point to different canonical products")
    if found:
        return db.get(CanonicalProduct, found[0], with_for_update=True)
    # Require a known brand and comparable pack before a name-only merge.
    if brand_id is None or not raw.pack:
        return None
    query = (
        select(CanonicalProduct, ProductFormulation)
        .join(ProductFormulation, ProductFormulation.product_id == CanonicalProduct.id)
        .where(CanonicalProduct.brand_id == brand_id, ProductFormulation.is_current)
    )
    candidates = [
        p
        for p, f in db.execute(query)
        if normalized(p.canonical_name) == normalized(raw.name)
        and pack_identity(f.packaging_hierarchy_jsonb.get("pack_string_raw") or "")
        == pack_identity(raw.pack)
    ]
    if len(candidates) != 1:
        return None
    return db.get(CanonicalProduct, candidates[0].id, with_for_update=True)


def publish_gold(
    db: Session, raw: RawProduct, baselines: list[PriceBaseline], as_of: date
) -> tuple[UUID, bool]:
    # Serialize identity creation even when the product has no pre-existing row to lock.
    db.execute(text("SELECT pg_advisory_xact_lock(846301)"))
    silver = normalize_silver(db, raw)
    brand_id = None
    if raw.brand:
        name = raw.brand.strip()
        brand = db.scalar(select(Brand).where(func.lower(Brand.canonical_name) == name.lower()))
        aliases = {normalized(name), *(normalized(a) for a in raw.brand_aliases)}
        if brand is None:
            matches = list(
                db.scalars(select(Brand).where(any_(Brand.normalized_aliases) == normalized(name)))
            )
            if len(matches) == 1:
                brand = matches[0]
        if brand is None:
            brand = Brand(canonical_name=name, normalized_aliases=sorted(aliases))
            db.add(brand)
            db.flush()
        else:
            brand.normalized_aliases = sorted(aliases.union(brand.normalized_aliases))
        brand_id = brand.id
        for item in raw.identifiers:
            if item.identifier_type == IdentifierType.MFR_ITEM_NUM:
                item.namespace = normalized(brand.canonical_name)
    product = resolve_product(db, raw, brand_id)
    if product is None:
        identity = content_digest(
            {
                "brand": raw.brand,
                "name": raw.name,
                "pack": raw.pack,
                "identifiers": [i.model_dump(mode="json") for i in raw.identifiers],
            }
        )
        slug = f"{normalized(raw.name).replace(' ', '-')[:90]}-{identity[:12]}"
        product = db.scalar(
            select(CanonicalProduct).where(CanonicalProduct.slug == slug).with_for_update()
        )
        if product is None:
            product = CanonicalProduct(
                slug=slug,
                canonical_name=raw.name,
                item_domain=silver.domain,
                brand_id=brand_id,
                category_path=[raw.category],
                short_description=raw.description,
                is_retail=raw.retail,
                is_foodservice=raw.foodservice,
                status="active",
            )
            db.add(product)
            db.flush()
    product.is_retail |= raw.retail
    product.is_foodservice |= raw.foodservice
    if product.brand_id is None:
        product.brand_id = brand_id
    for item in raw.identifiers:
        exists = db.scalar(
            select(ProductIdentifier.id).where(
                ProductIdentifier.identifier_type == item.identifier_type,
                ProductIdentifier.identifier_value == item.identifier_value,
                ProductIdentifier.namespace == item.namespace,
            )
        )
        if exists is None:
            db.add(
                ProductIdentifier(product_id=product.id, confidence=Decimal(1), **item.model_dump())
            )
    now = db.scalar(select(func.clock_timestamp()))
    assert now is not None
    current = db.scalar(
        select(ProductFormulation).where(
            ProductFormulation.product_id == product.id, ProductFormulation.is_current
        )
    )
    fields = dict(
        ingredient_statement_raw=raw.ingredients,
        nutrition_jsonb=silver.nutrition.model_dump(mode="json"),
        packaging_hierarchy_jsonb=silver.packaging.model_dump(mode="json"),
        storage_profile_jsonb=silver.storage.model_dump(mode="json"),
        license_tier=raw.evidence.license_tier,
        anomaly_flags=silver.nutrition.anomaly_flags,
    )
    digest = content_digest(
        {
            **fields,
            "allergens": [
                a.model_dump(mode="json", exclude={"evidence_id"}) for a in silver.assessments
            ],
        }
    )
    changed = current is None or (current.source_content_hash or current.content_hash) != digest
    # An RD review creates a successor without changing the source fingerprint.
    if changed:
        version = 1 if current is None else current.version_num + 1
        if current is not None:
            current.is_current = False
            current.effective_to = now
            db.flush()
        formulation = ProductFormulation(
            product_id=product.id,
            version_num=version,
            effective_from=now,
            is_current=True,
            content_hash=digest,
            source_content_hash=digest,
            source_evidence_id=silver.evidence_id,
            **fields,
        )
        db.add(formulation)
        db.flush()
        add_composition(db, formulation.id, silver.ingredients)
        add_assessments(db, formulation.id, silver.assessments)
    for active, channel in (
        (raw.retail, Channel.RETAIL),
        (raw.foodservice, Channel.FOODSERVICE_BROADLINE),
    ):
        if not active:
            continue
        band = estimate_price(raw.category, silver.pack, channel, baselines, as_of)
        if band is not None:
            last = db.scalar(
                select(PriceEstimate)
                .where(
                    PriceEstimate.product_id == product.id,
                    PriceEstimate.channel == channel,
                    PriceEstimate.as_of_date == band.as_of_date,
                    PriceEstimate.region_code == band.region_code,
                    PriceEstimate.pricing_uom == band.pricing_uom,
                )
                .order_by(PriceEstimate.as_of_date.desc(), PriceEstimate.id.desc())
                .limit(1)
            )
            if last is None or any(
                getattr(last, k) != v
                for k, v in band.model_dump().items()
                if k != "confidence_score"
            ):
                db.add(PriceEstimate(product_id=product.id, **band.model_dump()))
    db.flush()
    return product.id, changed
