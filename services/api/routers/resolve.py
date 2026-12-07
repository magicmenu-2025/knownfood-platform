from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import Field, model_validator
from sqlalchemy import and_, any_, func, or_, select
from sqlalchemy.orm import Session

from packages.core.enums import AllergenCode, AllergenState, IdentifierType, ItemDomain
from packages.core.models import Brand, CanonicalProduct, ProductFormulation, ProductIdentifier
from packages.core.schemas import BatchResolveRequest, BatchResolveResponse, ProductDataSheet
from packages.core.schemas.catalog import ResolveResult
from packages.core.schemas.profiles import Contract
from services.api.catalog import product_sheet
from services.api.dependencies import DB, require_principal
from services.pipelines.connectors.usda_fdc import gtin_identifiers
from services.pipelines.enrichment.publish_gold import normalized, pack_identity

router = APIRouter(tags=["Resolution"])
Short = Annotated[str, Field(min_length=1, max_length=240, pattern=r"\S")]
Method = Literal["exact_gtin", "exact_mfr", "fuzzy_trgm"]


class LineItem(Contract):
    mfr_num: Short | None = None
    gtin: Short | None = None
    brand: Short | None = None
    description: Short | None = None
    pack_size: Short | None = None

    @model_validator(mode="after")
    def has_lookup(self) -> "LineItem":
        if not (self.gtin or (self.mfr_num and self.brand) or self.description):
            raise ValueError("Supply a GTIN, a manufacturer number with brand, or a description")
        if self.gtin and not gtin_identifiers(self.gtin):
            raise ValueError("GTIN must be an 8-, 12-, 13-, or 14-digit string")
        return self


class LineBatch(Contract):
    items: Annotated[list[LineItem], Field(min_length=1, max_length=100)]


class Match(Contract):
    product_id: UUID
    match_confidence: float
    match_method: Method
    item_domain: ItemDomain
    pds: ProductDataSheet
    allergen_states: dict[AllergenCode, AllergenState]
    ingredient_dag_summary: dict[str, int]


class LineResult(Contract):
    line_index: int
    matches: list[Match]


class LineResponse(Contract):
    results: list[LineResult]


def candidates(db: Session, line: LineItem) -> list[tuple[CanonicalProduct, Method, float]]:
    p, ident = CanonicalProduct, ProductIdentifier
    base = select(p).where(p.status == "active")
    if line.gtin:
        ids = gtin_identifiers(line.gtin)
        matches = (
            db.scalars(
                base.join(ident, ident.product_id == p.id)
                .where(
                    or_(
                        *[
                            and_(
                                ident.identifier_type == i.identifier_type,
                                ident.identifier_value == i.identifier_value,
                                ident.namespace == i.namespace,
                            )
                            for i in ids
                        ]
                    )
                )
                .order_by(p.id)
            )
            .unique()
            .all()
        )
        if matches:
            return [(row, "exact_gtin", 1.0) for row in matches]
    by_brand = None
    if line.brand:
        brand = normalized(line.brand)
        by_brand = or_(
            any_(Brand.normalized_aliases) == brand,
            func.lower(Brand.canonical_name) == line.brand.strip().lower(),
        )
    if line.mfr_num and by_brand is not None:
        matches = (
            db.scalars(
                base.join(Brand, p.brand_id == Brand.id)
                .join(ident, ident.product_id == p.id)
                .where(
                    by_brand,
                    ident.identifier_type == IdentifierType.MFR_ITEM_NUM,
                    func.upper(ident.identifier_value) == line.mfr_num.strip().upper(),
                )
                .order_by(p.id)
            )
            .unique()
            .all()
        )
        if matches:
            return [(row, "exact_mfr", 0.98) for row in matches]
    if not line.description:
        return []
    q = normalized(line.description)
    similarity = func.greatest(
        func.similarity(p.canonical_name, q),
        func.similarity(func.coalesce(p.short_description, ""), q),
    )
    form = ProductFormulation
    query = (
        select(p, similarity, form.packaging_hierarchy_jsonb)
        .outerjoin(form, and_(form.product_id == p.id, form.is_current))
        .where(p.status == "active", similarity >= 0.2)
    )
    if by_brand is not None:
        query = query.join(Brand, p.brand_id == Brand.id).where(by_brand)
    scored: list[tuple[CanonicalProduct, Method, float]] = []
    for product, score, packaging in db.execute(query.order_by(similarity.desc(), p.id).limit(40)):
        raw_pack = (packaging or {}).get("pack_string_raw")
        if line.pack_size and raw_pack and pack_identity(line.pack_size) != pack_identity(raw_pack):
            continue
        bonus = 0.12 if line.pack_size and raw_pack else 0
        scored.append((product, "fuzzy_trgm", round(min(0.95, float(score) * 0.8 + bonus), 3)))
    return sorted(scored, key=lambda entry: (-entry[2], str(entry[0].id)))[:3]


@router.get("/v1/gs1/01/{gtin}")
def digital_link(gtin: Annotated[str, Path(pattern=r"^[0-9]{14}$")], db: DB) -> dict[str, str]:
    matches = candidates(db, LineItem(gtin=gtin))
    if len(matches) != 1:
        raise HTTPException(404, "No unique active product for this GTIN")
    product = matches[0][0]
    return {"product_id": str(product.id), "slug": product.slug}


@router.post("/v1/resolve/batch", dependencies=[Depends(require_principal)])
def resolve(
    request: LineBatch | BatchResolveRequest, db: DB
) -> LineResponse | BatchResolveResponse:
    if isinstance(request, BatchResolveRequest):
        if len(request.identifiers) > 100:
            raise HTTPException(422, "At most 100 identifiers are allowed")
        results = []
        for lookup in request.identifiers:
            pid = db.scalar(
                select(ProductIdentifier.product_id)
                .join(CanonicalProduct, ProductIdentifier.product_id == CanonicalProduct.id)
                .where(
                    CanonicalProduct.status == "active",
                    ProductIdentifier.identifier_type == lookup.identifier_type,
                    ProductIdentifier.identifier_value == lookup.identifier_value,
                    ProductIdentifier.namespace == lookup.namespace,
                )
            )
            results.append(ResolveResult(identifier=lookup, product_id=pid))
        return BatchResolveResponse(results=results)
    sheets: dict[UUID, ProductDataSheet] = {}
    cached: dict[str, list[Match]] = {}
    lines = []
    for index, line in enumerate(request.items):
        key = line.model_dump_json()
        if key not in cached:
            matches = []
            for row, method, confidence in candidates(db, line):
                if row.id not in sheets:
                    sheets[row.id] = product_sheet(db, row)
                pds = sheets[row.id]
                form = pds.formulation
                matches.append(
                    Match(
                        product_id=row.id,
                        match_confidence=confidence,
                        match_method=method,
                        item_domain=row.item_domain,
                        pds=pds,
                        allergen_states={
                            a.allergen_code: a.state for a in form.allergen_assessments
                        }
                        if form
                        else {},
                        ingredient_dag_summary={
                            "nodes": len(form.ingredient_nodes) if form else 0,
                            "edges": len(form.ingredient_edges) if form else 0,
                        },
                    )
                )
            cached[key] = matches
        lines.append(LineResult(line_index=index, matches=cached[key]))
    return LineResponse(results=lines)
