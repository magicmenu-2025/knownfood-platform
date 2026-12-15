from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field
from sqlalchemy import select

from packages.core.enums import AllergenState, VerificationTier
from packages.core.gastrophysics.colorimetry import ColorSample, Lab, Measurement
from packages.core.gastrophysics.geometry import Geometry
from packages.core.gastrophysics.pairing_engine import (
    Component,
    Compose,
    Pairing,
    audit_pairing,
    compose,
)
from packages.core.gastrophysics.plating_engine import Lighting, Observation, Plan, audit, specify
from packages.core.gastrophysics.rheology import Rheology
from packages.core.gastrophysics.thermodynamics import Thermal
from packages.core.models import AllergenAssessment, ProductFormulation
from packages.core.models.plating import PLATING_TABLES
from packages.core.schemas.plating import (
    Audited,
    Composed,
    MythRecord,
    PairingReport,
    Planned,
    ReferenceRecord,
    Simulated,
)
from services.api.dependencies import DB, require_principal

router = APIRouter(prefix="/v1", tags=["Gastrophysics"], dependencies=[Depends(require_principal)])


class ColorSimulation(ColorSample):
    kind: Literal["color"]


class ThermalSimulation(Thermal):
    kind: Literal["thermal"]
    compare: bool = False

    def calculate(self) -> dict[str, object]:
        result = super().calculate()
        if self.compare:
            result["comparison"] = {
                str(temp): Thermal.model_validate(
                    self.model_dump(exclude={"kind", "compare", "vessel_temp_c"})
                    | {"vessel_temp_c": temp}
                ).calculate()
                for temp in (21, 55)
            }
        return result


class RheologySimulation(Rheology):
    kind: Literal["rheology"]


class GeometrySimulation(Geometry):
    kind: Literal["geometry"]


class MatrixSimulation(Measurement):
    kind: Literal["matrix"]
    table: Lab

    def calculate(self) -> dict[str, object]:
        from packages.core.gastrophysics.registry import CATALOG

        return {
            "rows": [
                {
                    "food": p["name"],
                    "vessel": v["sku"],
                    **ColorSample(
                        food=p["cie_lab"], vessel=v["cie_lab"], table=self.table
                    ).calculate(),
                }
                for p in CATALOG["pigments"]
                for v in CATALOG["vessels"]
            ]
        }


class LightSimulation(Lighting):
    kind: Literal["lighting"]
    fine_dining: bool = False

    def calculate(self) -> dict[str, object]:
        return {
            "qualified": self.passes(self.fine_dining),
            "spec_id": "KKQ-5102",
            "ref_ids": ["REF-P17", "REF-P19"],
        }


Simulation = Annotated[
    ColorSimulation
    | ThermalSimulation
    | RheologySimulation
    | GeometrySimulation
    | MatrixSimulation
    | LightSimulation,
    Field(discriminator="kind"),
]


class AuditRequest(Observation):
    spec_request_id: UUID


def load_exclusions(db: DB, components: list[Component], excluded: set[str]) -> None:
    if not excluded:
        return
    a = AllergenAssessment
    query = (
        select(a.formulation_id, a.allergen_code)
        .join(ProductFormulation, ProductFormulation.id == a.formulation_id)
        .where(
            a.formulation_id.in_([c.formulation_id for c in components if c.formulation_id]),
            ProductFormulation.is_current,
            a.state == AllergenState.VERIFIED_FREE_FROM,
            a.verification_tier.in_(
                [VerificationTier.BRAND_ATTESTED, VerificationTier.RD_REVIEWED]
            ),
        )
    )
    verified: dict[UUID, set[str]] = {}
    for id_, code in db.execute(query):
        verified.setdefault(id_, set()).add(str(code))
    for c in components:
        if c.formulation_id:
            c._verified_exclusions = verified.get(c.formulation_id, set())


@router.post("/pairings/compose", response_model=Composed, response_model_exclude_unset=True)
def compose_plate(payload: Compose, db: DB) -> dict[str, Any]:
    load_exclusions(
        db,
        [payload.primary_anchor, *payload.candidates],
        payload.dietary_constraints.allergens_excluded,
    )
    return compose(payload)


@router.post("/pairings/audit", response_model=PairingReport, response_model_exclude_unset=True)
def audit_components(payload: Pairing, db: DB) -> dict[str, Any]:
    load_exclusions(db, payload.components, payload.dietary_constraints.allergens_excluded)
    return audit_pairing(payload)


@router.post("/plating/simulate", response_model=Simulated, response_model_exclude_unset=True)
def simulate(payload: Simulation) -> dict[str, object]:
    result = payload.calculate()
    refs = result.get("ref_ids") or ["REF-P17", "REF-P19"]
    return result | dict(
        provenance=dict(
            ref_ids=refs,
            basis="C",
            evidence_tier="PHYSICS_INVARIANT"
            if isinstance(payload, ThermalSimulation)
            else "LIT_CONTEXT_DEPENDENT",
            pedigree_basis="KF-S",
            replication_caveat=result.get(
                "replication_caveat",
                "Design limits and craft guidance apply to the stated service conditions.",
            ),
        )
    )


@router.post("/plating/specify", response_model=Planned, response_model_exclude_unset=True)
def specify_plate(payload: Plan, request: Request, db: DB) -> dict[str, Any]:
    result = specify(payload)
    identifier = uuid4()
    db.execute(
        PLATING_TABLES["plating_requests"]
        .insert()
        .values(
            id=identifier,
            api_key_id=request.state.principal.key_id,
            payload=payload.model_dump(mode="json"),
        )
    )
    return result | dict(spec_request_id=str(identifier))


@router.post("/plating/audit", response_model=Audited, response_model_exclude_unset=True)
async def audit_plate(payload: AuditRequest, request: Request, db: DB) -> dict[str, Any]:
    table = PLATING_TABLES["plating_requests"]
    stored = db.scalar(
        select(table.c.payload).where(
            table.c.id == payload.spec_request_id,
            table.c.api_key_id == request.state.principal.key_id,
        )
    )
    if stored is None:
        raise HTTPException(404, "Plating specification unavailable")
    plan = Plan.model_validate(stored)
    load_exclusions(db, plan.components, plan.dietary_constraints.allergens_excluded)
    from starlette.concurrency import run_in_threadpool

    from packages.core.gastrophysics.plating_engine import block, hazards, semantic_triage
    from services.api.plating_photo import station_photo

    # Recorded clinical hazards take precedence even when a photo is unavailable.
    reasons = hazards(
        plan, payload.bedside, plan.iddsi_level or plan.dietary_constraints.iddsi_level, True
    )
    if plan.mode == "clinical_iddsi" and (
        any(t.free_liquid_halo for t in (payload.telemetry, payload.camera_calibration) if t)
    ):
        reasons.append("Free liquid halo observed")
    if reasons:
        return block(reasons)
    if (
        payload.overhead_image_uri
        and payload.camera_calibration
        and not payload.camera_calibration.image_base64
    ):
        payload.camera_calibration.image_base64 = await run_in_threadpool(
            station_photo, payload.overhead_image_uri, str(request.state.principal.key_id)
        )
    result = await run_in_threadpool(audit, plan, payload)
    if payload.overhead_image_uri:
        result["semantic_annotation"] = await semantic_triage(
            payload.overhead_image_uri, getattr(request.app.state, "plating_semantic_hook", None)
        )
    return result


@router.get("/knowledge/myths", response_model=list[MythRecord], response_model_exclude_unset=True)
def myths(db: DB, domain: str | None = None, verdict: str | None = None) -> list[dict[str, Any]]:
    t = PLATING_TABLES["debunked_myths"]
    q = select(t.c.payload)
    if domain:
        q = q.where(t.c.domain == domain)
    if verdict:
        q = q.where(t.c.verdict_badge == verdict)
    return list(db.scalars(q.order_by(t.c.myth_id)))


@router.get(
    "/knowledge/myths/{myth_id}", response_model=MythRecord, response_model_exclude_unset=True
)
def myth(myth_id: str, db: DB) -> dict[str, Any]:
    t = PLATING_TABLES["debunked_myths"]
    row = db.scalar(select(t.c.payload).where(t.c.myth_id == myth_id.upper()))
    if row is None:
        raise HTTPException(404, "Unknown myth ID")
    return dict(row)


@router.get(
    "/knowledge/references", response_model=list[ReferenceRecord], response_model_exclude_unset=True
)
def references(
    db: DB, tier: Annotated[int | None, Field(ge=1, le=4)] = None
) -> list[dict[str, Any]]:
    t = PLATING_TABLES["evidence_references"]
    q = select(t.c.payload)
    if tier:
        q = q.where(t.c.tier == tier)
    return list(db.scalars(q.order_by(t.c.ref_id)))


@router.get(
    "/knowledge/references/{ref_id}",
    response_model=ReferenceRecord,
    response_model_exclude_unset=True,
)
def reference(ref_id: str, db: DB) -> dict[str, Any]:
    t = PLATING_TABLES["evidence_references"]
    row = db.scalar(select(t.c.payload).where(t.c.ref_id == ref_id.upper()))
    if row is None:
        raise HTTPException(404, "Unknown reference ID")
    return dict(row)
