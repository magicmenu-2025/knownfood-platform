import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import any_, func, select, text, tuple_
from sqlalchemy.orm import Session

from packages.core.enums import IdentifierType, LicenseTier
from packages.core.models import (
    Brand,
    CanonicalProduct,
    ProductFormulation,
    ProductIdentifier,
)
from packages.core.models.base import JSONDict
from packages.core.parsers.pack_size import parse_pack_size
from packages.core.pricing.estimator_v1 import PriceBaseline
from packages.core.schemas import PriceEstimateDTO

from .normalize_silver import RawProduct, add_assessments, add_composition, normalize_silver
from .reprice import PriceKey, daily_estimates, write_prices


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


IdentityKey = tuple[IdentifierType, str, str]


def product_slug(raw: RawProduct) -> str:
    identity = content_digest(
        {
            "brand": raw.brand,
            "name": raw.name,
            "pack": raw.pack,
            "identifiers": [i.model_dump(mode="json") for i in raw.identifiers],
        }
    )
    return f"{normalized(raw.name).replace(' ', '-')[:90]}-{identity[:12]}"


def prepare_brand(db: Session, raw: RawProduct, brands: dict[str, Brand]) -> None:
    if raw.brand:
        name = raw.brand.strip()
        brand = brands.get(name.lower()) or db.scalar(
            select(Brand).where(func.lower(Brand.canonical_name) == name.lower())
        )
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
        brands[name.lower()] = brand
        for item in raw.identifiers:
            if item.identifier_type == IdentifierType.MFR_ITEM_NUM:
                item.namespace = normalized(brand.canonical_name)


FallbackKey = tuple[UUID, str, tuple[object, ...]]


def fallback_ids(
    db: Session, rows: list[RawProduct], brands: dict[str, Brand], exact: set[UUID]
) -> tuple[set[UUID], set[FallbackKey]]:
    # A popular label can match thousands of products. Stream only candidate keys.
    # Keep at most one extra product per requested name/pack; two outside the exact
    # set remain ambiguous throughout this batch, since neither can be changed.
    wanted = {
        (brands[r.brand.strip().lower()].id, normalized(r.name), pack_identity(r.pack))
        for r in rows
        if r.brand and r.pack
    }
    if not wanted:
        return set(), set()
    p, f = CanonicalProduct, ProductFormulation
    normalized_name = func.trim(
        func.regexp_replace(func.lower(p.canonical_name), "[^a-z0-9]+", " ", "g")
    )
    pairs = {(brand, name) for brand, name, pack in wanted}
    # PostgreSQL 16 lower() and Python casefold() differ on some non-ASCII names.
    possible_name = tuple_(p.brand_id, normalized_name).in_(pairs) | (
        p.brand_id.in_({brand.id for brand in brands.values()})
        & (func.octet_length(p.canonical_name) != func.length(p.canonical_name))
    )
    query = (
        select(
            p.id,
            p.brand_id,
            p.canonical_name,
            f.packaging_hierarchy_jsonb["pack_string_raw"].astext,
        )
        .join(f, (f.product_id == p.id) & f.is_current)
        .where(possible_name)
        .execution_options(yield_per=500)
    )
    unique: dict[FallbackKey, UUID] = {}
    ambiguous: set[FallbackKey] = set()
    with db.execute(query) as candidates:
        for pid, brand, name, pack in candidates:
            if pid in exact:
                continue
            key = (brand, normalized(name), pack_identity(pack or ""))
            if key not in wanted or key in ambiguous:
                continue
            if key in unique:
                del unique[key]
                ambiguous.add(key)
            else:
                unique[key] = pid
    return set(unique.values()), ambiguous


@dataclass
class BatchResolution:
    identifiers: dict[IdentityKey, UUID]
    brands: dict[str, Brand]
    products: dict[UUID, CanonicalProduct]
    slugs: dict[str, CanonicalProduct]
    ambiguous: set[FallbackKey]
    names: dict[str, list[CanonicalProduct]]
    current: dict[UUID, ProductFormulation]
    now: datetime
    estimates: dict[PriceKey, PriceEstimateDTO]
    inserted: int = 0
    anomalies: int = 0

    @classmethod
    def load(
        cls, db: Session, rows: list[RawProduct], price_date: date | None
    ) -> "BatchResolution":
        if any(raw.evidence.license_tier == LicenseTier.ODBL_SHARE_ALIKE_ISOLATED for raw in rows):
            raise ValueError("ODbL records cannot enter the canonical pipeline")
        db.execute(text("SELECT pg_advisory_xact_lock(846301)"))
        brands: dict[str, Brand] = {}
        for raw in rows:
            prepare_brand(db, raw, brands)
        keys = {
            (i.identifier_type, i.identifier_value, i.namespace)
            for row in rows
            for i in row.identifiers
        }
        # Namespace is checked after brand alias canonicalization, including in-batch inserts.
        lookup = select(
            ProductIdentifier.identifier_type,
            ProductIdentifier.identifier_value,
            ProductIdentifier.namespace,
            ProductIdentifier.product_id,
        ).where(
            tuple_(
                ProductIdentifier.identifier_type,
                ProductIdentifier.identifier_value,
                ProductIdentifier.namespace,
            ).in_(keys)
        )
        identifiers = {(kind, value, ns): pid for kind, value, ns, pid in db.execute(lookup)}
        exact = set(identifiers.values())
        exact.update(
            db.scalars(
                select(CanonicalProduct.id).where(
                    CanonicalProduct.slug.in_({product_slug(row) for row in rows})
                )
            )
        )
        fallback, ambiguous = fallback_ids(db, rows, brands, exact)
        query = (
            select(CanonicalProduct)
            .where(CanonicalProduct.id.in_(exact | fallback))
            .order_by(CanonicalProduct.id)
            .with_for_update()
        )
        products = {p.id: p for p in db.scalars(query)}
        current = {
            f.product_id: f
            for f in db.scalars(
                select(ProductFormulation).where(
                    ProductFormulation.is_current,
                    ProductFormulation.product_id.in_(products.keys()),
                )
            )
        }
        names: dict[str, list[CanonicalProduct]] = {}
        for product in products.values():
            names.setdefault(normalized(product.canonical_name), []).append(product)
        now = db.scalar(select(func.clock_timestamp()))
        assert now is not None
        return cls(
            identifiers,
            brands,
            products,
            {p.slug: p for p in products.values()},
            ambiguous,
            names,
            current,
            now,
            daily_estimates(db, products, price_date) if price_date else {},
        )


def resolve_product(
    raw: RawProduct, brand_id: UUID | None, batch: BatchResolution
) -> CanonicalProduct | None:
    found = [
        batch.identifiers[key]
        for i in raw.identifiers
        if (key := (i.identifier_type, i.identifier_value, i.namespace)) in batch.identifiers
    ]
    if len(set(found)) > 1:
        raise ValueError("source identifiers point to different canonical products")
    if found:
        return batch.products[found[0]]
    # Different USDA trade identities can have identical names and package descriptions.
    if raw.evidence.source_system == "usda_fdc" and any(
        i.identifier_type == IdentifierType.GTIN_14 for i in raw.identifiers
    ):
        return None
    # Require a known brand and comparable pack before a name-only merge.
    if brand_id is None or not raw.pack:
        return None
    if (brand_id, normalized(raw.name), pack_identity(raw.pack)) in batch.ambiguous:
        return None
    candidates = [
        product
        for product in batch.names.get(normalized(raw.name), [])
        if product.brand_id == brand_id
        and (current := batch.current.get(product.id))
        and pack_identity(current.packaging_hierarchy_jsonb.get("pack_string_raw") or "")
        == pack_identity(raw.pack)
    ]
    return candidates[0] if len(candidates) == 1 else None


def publish_gold(
    db: Session,
    raw: RawProduct,
    baselines: list[PriceBaseline],
    as_of: date,
    batch: BatchResolution | None = None,
) -> tuple[UUID, bool]:
    # Serialize identity creation even when the product has no pre-existing row to lock.
    if batch is None:
        batch = BatchResolution.load(db, [raw], as_of if baselines else None)
    silver = normalize_silver(db, raw)
    brand_id = None
    if raw.brand:
        brand_id = batch.brands[raw.brand.strip().lower()].id
    product = resolve_product(raw, brand_id, batch)
    if product is None:
        slug = product_slug(raw)
        product = batch.slugs.get(slug)
        if product is None:
            batch.inserted += 1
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
            batch.slugs[slug] = product
            batch.products[product.id] = product
            batch.names.setdefault(normalized(raw.name), []).append(product)
    product.is_retail |= raw.retail
    product.is_foodservice |= raw.foodservice
    if product.brand_id is None:
        product.brand_id = brand_id
    for item in raw.identifiers:
        key = (item.identifier_type, item.identifier_value, item.namespace)
        if key not in batch.identifiers:
            batch.identifiers[key] = product.id
            db.add(
                ProductIdentifier(product_id=product.id, confidence=Decimal(1), **item.model_dump())
            )
    now = batch.now
    current = batch.current.get(product.id)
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
    batch.anomalies += bool(silver.nutrition.anomaly_flags)
    if changed:
        product.updated_at = now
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
        batch.current[product.id] = formulation
        add_composition(db, formulation.id, silver.ingredients)
        add_assessments(db, formulation.id, silver.assessments)
    write_prices(db, product, raw.category, silver.pack, baselines, as_of, batch.estimates)
    db.flush()
    return product.id, changed
