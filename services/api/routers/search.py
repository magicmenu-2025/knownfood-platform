from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy import String, cast, func, literal_column, select
from sqlalchemy.orm import Session

from packages.core.enums import AllergenCode, AllergenState, ApiTier, ItemDomain, VerificationTier
from packages.core.models import (
    AllergenAssessment,
    CanonicalProduct,
    OffProduct,
    ProductFormulation,
)
from services.api.auth.meter import Principal
from services.api.dependencies import DB

router = APIRouter(tags=["Search"])


@router.get("/v1/search")
def search(
    db: DB,
    request: Request,
    response: Response,
    q: Annotated[str, Query(max_length=200)] = "",
    channel: Literal["retail", "foodservice"] | None = None,
    item_domain: ItemDomain | None = None,
    exclude_allergens: Annotated[list[AllergenCode] | None, Query()] = None,
    allow_nii: bool = False,
    category: Annotated[str | None, Query(max_length=120)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    include_odbl_fallback: bool = False,
) -> dict[str, Any]:
    q = q.strip()
    product = CanonicalProduct
    query = select(product).where(product.status == "active")
    if q:
        ts = func.websearch_to_tsquery(literal_column("'english'::regconfig"), q)
        similarity = func.greatest(
            func.similarity(product.canonical_name, q),
            func.similarity(func.coalesce(product.short_description, ""), q),
        )
        query = query.where(
            product.search_tsv.op("@@")(ts)
            | product.canonical_name.op("%")(q)
            | product.short_description.op("%")(q)
        ).order_by((func.ts_rank_cd(product.search_tsv, ts) + similarity).desc())
    if channel is not None:
        query = query.where(
            product.is_foodservice if channel == "foodservice" else product.is_retail
        )
    if item_domain is not None:
        query = query.where(product.item_domain == item_domain)
    if category is not None:
        query = query.where(
            func.lower(func.array_to_string(product.category_path, "/")).contains(
                category.lower(), autoescape=True
            )
        )
    for code in set(exclude_allergens or []):
        a = AllergenAssessment
        allowed = (a.state == AllergenState.VERIFIED_FREE_FROM) & a.verification_tier.in_(
            [VerificationTier.BRAND_ATTESTED, VerificationTier.RD_REVIEWED]
        )
        if allow_nii:
            allowed |= a.state == AllergenState.NOT_INTENTIONALLY_INCLUDED
        exists = (
            select(a.id)
            .join(ProductFormulation, a.formulation_id == ProductFormulation.id)
            .where(
                ProductFormulation.product_id == product.id,
                ProductFormulation.is_current,
                a.allergen_code == code,
                allowed,
            )
        )
        query = query.where(exists.exists())
    found = list(
        db.scalars(query.order_by(product.canonical_name, product.id).limit(limit).offset(offset))
    )
    principal: Principal | None = request.state.principal
    if include_odbl_fallback and principal is not None and principal.tier != ApiTier.FREE:
        raise HTTPException(403, "ODbL fallback is available only for public or Free reads")
    isolated: list[dict[str, Any]] = []
    if (
        include_odbl_fallback
        and not found
        and q
        and not any((channel, item_domain, exclude_allergens, category, offset))
    ):
        engine = request.app.state.odbl_engine
        if engine is not None:
            with Session(engine) as fallback:
                name = OffProduct.payload["product_name"].as_string()
                candidates = fallback.scalars(
                    select(OffProduct)
                    .where(
                        (OffProduct.code == q) | cast(name, String).icontains(q, autoescape=True)
                    )
                    .order_by(OffProduct.code)
                    .limit(limit)
                )
                isolated = [
                    {
                        "code": row.code,
                        "product_name": row.payload.get("product_name"),
                        "source_url": row.source_url,
                        "license": "ODbL-1.0",
                    }
                    for row in candidates
                ]
            if isolated:
                response.headers["X-Data-License"] = "ODbL-1.0"
                response.headers["X-Data-Attribution"] = (
                    "Open Food Facts (https://world.openfoodfacts.org/)"
                )
                response.headers["Cache-Control"] = "private, no-store"
    return {
        "results": [
            {
                "id": p.id,
                "slug": p.slug,
                "name": p.canonical_name,
                "short_description": p.short_description,
                "item_domain": p.item_domain,
                "category_path": p.category_path,
            }
            for p in found
        ],
        "allergen_filter": {
            "exclude": exclude_allergens or [],
            "allow_nii": allow_nii,
            "required_state": "VERIFIED_FREE_FROM_OR_NII" if allow_nii else "VERIFIED_FREE_FROM",
        },
        "odbl_fallback": isolated,
        "limit": limit,
        "offset": offset,
    }


@router.get("/v1/stats")
def catalog_stats(db: DB) -> dict[str, int]:
    """Verified formulations have at least one RD-reviewed or brand-attested assessment."""
    from packages.core.models import RecallEvent

    verified = (
        select(AllergenAssessment.id)
        .where(
            AllergenAssessment.formulation_id == ProductFormulation.id,
            AllergenAssessment.verification_tier.in_(
                [VerificationTier.RD_REVIEWED, VerificationTier.BRAND_ATTESTED]
            ),
        )
        .exists()
    )
    counts = db.execute(
        select(
            select(func.count())
            .select_from(CanonicalProduct)
            .where(CanonicalProduct.status == "active")
            .scalar_subquery(),
            select(func.count())
            .select_from(ProductFormulation)
            .join(CanonicalProduct, CanonicalProduct.id == ProductFormulation.product_id)
            .where(ProductFormulation.is_current, CanonicalProduct.status == "active", verified)
            .scalar_subquery(),
            select(func.count())
            .select_from(RecallEvent)
            .where(
                func.lower(RecallEvent.status).in_(["ongoing", "active"]),
                RecallEvent.raw_record["undeclared_allergens"] != [],
            )
            .scalar_subquery(),
        )
    ).one()
    return dict(indexed_skus=counts[0], verified_formulations=counts[1], active_recalls=counts[2])
