from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from packages.core.enums import AllergenCode
from packages.core.models import RecallEvent, RecallProduct
from packages.core.schemas.catalog import RecallDTO
from services.api.dependencies import DB

router = APIRouter(tags=["Recalls"])


@router.get("/v1/recalls")
def recalls(
    db: DB,
    allergen: AllergenCode | None = None,
    product_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> dict[str, Any]:
    row = RecallEvent
    query = select(row).where(
        func.lower(row.status).in_(["ongoing", "active"]),
        row.raw_record["undeclared_allergens"] != [],
    )
    if allergen is not None:
        query = query.where(row.raw_record.contains({"undeclared_allergens": [allergen.value]}))
    if product_id is not None:
        query = query.join(RecallProduct, RecallProduct.recall_id == row.id).where(
            RecallProduct.product_id == product_id
        )
    result = db.scalars(
        query.order_by(row.report_date.desc().nulls_last(), row.source_reference)
        .limit(limit)
        .offset(offset)
    )
    return {
        "results": [
            {
                **RecallDTO.model_validate(r).model_dump(),
                "undeclared_allergens": r.raw_record.get("undeclared_allergens", []),
                "affected_upcs": r.raw_record.get("affected_upcs", []),
                "affected_brands": r.raw_record.get("affected_brands", []),
            }
            for r in result
        ]
    }
