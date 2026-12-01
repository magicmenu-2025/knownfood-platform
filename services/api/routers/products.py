from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from packages.core.models import ProductFormulation
from packages.core.schemas import ProductDataSheet
from services.api.catalog import (
    current_form,
    evidence,
    find_product,
    formulation_dto,
    product_sheet,
)
from services.api.dependencies import DB

router = APIRouter(prefix="/v1/products", tags=["Products"])


@router.get("/{id_or_slug}")
def product(id_or_slug: str, db: DB) -> ProductDataSheet:
    return product_sheet(db, find_product(db, id_or_slug))


@router.get("/{id}/graph")
def graph(id: UUID, db: DB) -> dict[str, Any]:
    row = current_form(db, find_product(db, str(id)).id)
    if row is None:
        raise HTTPException(404, "No current formulation")
    form = formulation_dto(db, row)
    return {
        "formulation_id": form.id,
        "ingredient_nodes": form.ingredient_nodes,
        "ingredient_edges": form.ingredient_edges,
        "root_ids": form.ingredient_ids(),
        "allergen_assessments": form.allergen_assessments,
        "evidence": evidence(db, [a.evidence_id for a in form.allergen_assessments]),
    }


@router.get("/{id}/versions")
def versions(id: UUID, db: DB) -> dict[str, Any]:
    find_product(db, str(id))
    forms = [
        formulation_dto(db, f)
        for f in db.scalars(
            select(ProductFormulation)
            .where(ProductFormulation.product_id == id)
            .order_by(ProductFormulation.version_num.desc())
        )
    ]
    return {
        "versions": forms,
        "evidence": evidence(db, [a.evidence_id for f in forms for a in f.allergen_assessments]),
    }
