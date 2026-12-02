from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field, model_validator
from sqlalchemy import func, select

from packages.core.enums import AllergenCode, AllergenState, ReviewStatus, VerificationTier
from packages.core.models import (
    EvidenceArtifact,
    FormulationIngredientEdge,
    ProductFormulation,
    ReviewDecision,
)
from packages.core.schemas.catalog import AllergenAssessmentDTO
from packages.core.schemas.profiles import Contract, Text
from services.api.auth.meter import Principal
from services.api.catalog import current_form, find_product, formulation_dto, graph_edges
from services.api.dependencies import DB, require_principal
from services.pipelines.enrichment.normalize_silver import add_assessments
from services.pipelines.enrichment.publish_gold import content_digest

router = APIRouter(tags=["Reviews"])


class ReviewRequest(Contract):
    product_id: UUID
    formulation_id: UUID
    evidence_id: UUID
    allergen_code: AllergenCode | None = None
    state: Literal[AllergenState.VERIFIED_FREE_FROM, AllergenState.CONTAINS] | None = None
    clear_nutrition_flags: Annotated[list[Text], Field(max_length=30)] = Field(default_factory=list)
    affirmative_evidence: bool = False
    notes: Annotated[str, Field(min_length=8, max_length=4000, pattern=r"\S")]

    @model_validator(mode="after")
    def check_action(self) -> "ReviewRequest":
        if (self.allergen_code is None) != (self.state is None):
            raise ValueError("Provide both allergen code and target state")
        if self.state is None and not self.clear_nutrition_flags:
            raise ValueError("Specify an allergen or nutrition review")
        if self.state == AllergenState.VERIFIED_FREE_FROM and not self.affirmative_evidence:
            raise ValueError("Affirmative evidence is required for VERIFIED_FREE_FROM")
        return self


def reviewer(request: Request) -> str:
    principal: Principal | None = request.state.principal
    if principal is None or principal.reviewer_id is None:
        raise HTTPException(403, "An RD reviewer credential is required")
    return principal.reviewer_id


def audit(row: ReviewDecision) -> dict[str, Any]:
    return {
        "id": row.id,
        "product_id": row.entity_id,
        "reviewer_id": row.reviewer_id,
        "reviewer_role": row.reviewer_role,
        "decision_status": row.decision_status,
        "notes": row.notes,
        "created_at": row.created_at,
        "previous_formulation_id": row.previous_formulation_id,
        "resulting_formulation_id": row.resulting_formulation_id,
        "evidence_id": row.evidence_id,
        "changes": row.changes_jsonb,
    }


@router.post("/v1/reviews", status_code=201, dependencies=[Depends(require_principal)])
def review(payload: ReviewRequest, request: Request, db: DB) -> dict[str, Any]:
    rd_id = reviewer(request)
    product = find_product(db, str(payload.product_id), lock=True)
    row = current_form(db, product.id)
    if row is None or row.id != payload.formulation_id:
        raise HTTPException(409, "Review requires the current formulation ID")
    old = formulation_dto(db, row)
    source = db.get(EvidenceArtifact, payload.evidence_id)
    if source is None:
        raise HTTPException(422, "Canonical evidence does not exist")
    assessments = {a.allergen_code: a for a in old.allergen_assessments}
    changes: dict[str, Any] = {}
    if payload.allergen_code is not None and payload.state is not None:
        prior = assessments.get(payload.allergen_code)
        if (
            payload.state == AllergenState.VERIFIED_FREE_FROM
            and prior
            and (prior.evidence_id == source.id and prior.state != AllergenState.VERIFIED_FREE_FROM)
        ):
            raise HTTPException(
                422, "Supply affirmative evidence independent of the prior declaration"
            )
        if payload.state == AllergenState.VERIFIED_FREE_FROM:
            attestation = source.raw_excerpt_jsonb
            statement = attestation.get("statement")
            if (
                attestation.get("product_id") != str(product.id)
                or attestation.get("attested_allergen") != payload.allergen_code.value
                or attestation.get("attested_state") != payload.state.value
                or not isinstance(statement, str)
                or not statement.strip()
            ):
                raise HTTPException(
                    422, "Evidence must explicitly attest this product and allergen"
                )
        new = AllergenAssessmentDTO(
            allergen_code=payload.allergen_code,
            state=payload.state,
            source_code_raw=f"RD reviewed: {payload.state.value}",
            confidence_score=1,
            verification_tier=VerificationTier.RD_REVIEWED,
            evidence_id=source.id,
        )
        assessments[payload.allergen_code] = new
        changes["allergen"] = {
            "before": prior.model_dump(mode="json") if prior else None,
            "after": new.model_dump(mode="json"),
        }
    cleared = set(payload.clear_nutrition_flags)
    if not cleared <= set(row.anomaly_flags).union(old.nutrition_jsonb.anomaly_flags):
        raise HTTPException(422, "Unknown active nutrition anomaly")
    if cleared:
        changes["cleared_nutrition_flags"] = sorted(cleared)
    now = db.scalar(select(func.clock_timestamp()))
    assert now is not None
    product.updated_at = now
    edges = graph_edges(db, row.id)
    row.is_current = False
    row.effective_to = now
    db.flush()
    new_form = ProductFormulation(
        product_id=product.id,
        version_num=row.version_num + 1,
        effective_from=now,
        is_current=True,
        ingredient_statement_raw=row.ingredient_statement_raw,
        license_tier=row.license_tier,
        source_content_hash=row.source_content_hash or row.content_hash,
        source_evidence_id=row.source_evidence_id,
        content_hash=content_digest(
            {"previous_content_hash": row.content_hash, "decision": changes}
        ),
        storage_profile_jsonb=row.storage_profile_jsonb,
        packaging_hierarchy_jsonb=row.packaging_hierarchy_jsonb,
        nutrition_jsonb={
            **row.nutrition_jsonb,
            "anomaly_flags": [f for f in old.nutrition_jsonb.anomaly_flags if f not in cleared],
        },
        anomaly_flags=[f for f in row.anomaly_flags if f not in cleared],
    )
    db.add(new_form)
    db.flush()
    for edge in edges:
        data = {
            column.name: getattr(edge, column.name)
            for column in FormulationIngredientEdge.__table__.columns
            if column.name not in {"id", "formulation_id"}
        }
        db.add(FormulationIngredientEdge(formulation_id=new_form.id, **data))
        db.flush()
    add_assessments(db, new_form.id, list(assessments.values()))
    decision = ReviewDecision(
        entity_type="product",
        entity_id=product.id,
        reviewer_id=rd_id,
        reviewer_role="rd",
        decision_status=ReviewStatus.APPROVED,
        notes=payload.notes,
        previous_formulation_id=row.id,
        resulting_formulation_id=new_form.id,
        evidence_id=source.id,
        changes_jsonb=changes,
    )
    db.add(decision)
    db.flush()
    return audit(decision)


@router.get("/v1/products/{id}/reviews", dependencies=[Depends(require_principal)])
def review_history(id: UUID, request: Request, db: DB) -> dict[str, Any]:
    reviewer(request)
    find_product(db, str(id))
    return {
        "results": [
            audit(row)
            for row in db.scalars(
                select(ReviewDecision)
                .where(ReviewDecision.entity_id == id, ReviewDecision.entity_type == "product")
                .order_by(ReviewDecision.created_at.desc(), ReviewDecision.id)
            )
        ]
    }
