from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Query, Request
from pydantic import Field
from sqlalchemy import select, update

from app.api.dags import DB, Actor, KnownFood
from app.db.models import DagRevision, DietProtocol, FoodPersona, Json, RecipeDag, ScopedToken
from app.services.constraint_merger import (
    CompiledConstraintEnvelope,
    Rules,
    compile_constraints,
    merge_rules,
)
from app.services.dag_compiler import DagCompiler
from app.services.dag_models import POSITIVE, InputModel
from app.services.dag_service import fail
from app.services.diet_service import (
    DietInput,
    activated_diets,
    diet_wire,
    from_wire,
    verify_governance,
)
from app.services.fhir_adapter import parse_nutrition_order
from app.services.token_service import issue_scope, scoped_snapshot
from openfood_schemas.diet import DietProtocolV1
from openfood_schemas.persona import CulturalLaw, FhirNutritionOrderRef, FlourishingGoal, PersonaV1
from openfood_schemas.persona import FoodPersona as WirePersona

router = APIRouter(prefix="/v1", tags=["Diet commons and personas"])


class Household(InputModel):
    dietary_laws: list[CulturalLaw] = Field(default_factory=list)


class PersonaInput(InputModel):
    display_name: Annotated[str, Field(min_length=1, max_length=200)] = "Food persona"
    safety_boundaries: Rules = Field(default_factory=Rules)
    linked_diet_uris: list[Annotated[str, Field(pattern=r"^lk:diet:[a-z0-9-]+(?:@[^@]+)?$")]] = (
        Field(default_factory=list, max_length=100)
    )
    flourishing_goals: list[FlourishingGoal] = Field(default_factory=list)
    cultural_household: Household = Field(default_factory=Household)
    fhir_nutrition_order_refs: list[FhirNutritionOrderRef] = Field(default_factory=list)


class Scope(InputModel):
    audience: Literal["recipe-compiler"] | UUID = "recipe-compiler"
    ttl_seconds: Annotated[int, Field(ge=1, le=86400)] = 900


class Evaluation(InputModel):
    token: Annotated[str, Field(min_length=1, max_length=131072)]
    dag_revision: UUID | Annotated[str, Field(pattern=r"^lk:dag:[a-z0-9-]+@[^@]+$")]
    servings: POSITIVE = 1


def persona_data(row: FoodPersona) -> Json:
    return {
        k: getattr(row, k if k == "display_name" else k + "_jsonb")
        for k in PersonaInput.model_fields
    }


def persona_view(row: FoodPersona) -> Json:
    data = persona_data(row)
    safety = data["safety_boundaries"]
    wire = {
        "type": "FOOD_PERSONA",
        "persona_id": str(row.id),
        "allergies": safety["allergies"],
        "drug_nutrient_flags": safety["drug_nutrient_flags"],
        "linked_diet_uris": [u.split("@")[0] for u in data["linked_diet_uris"]],
        "flourishing_goals": data["flourishing_goals"],
        "cultural_laws": sorted(
            set(data["cultural_household"]["dietary_laws"] + safety["dietary_laws"])
        ),
        "reheat_equipment": safety["reheat_equipment"],
        "fhir_nutrition_order_refs": data["fhir_nutrition_order_refs"],
    }
    if safety.get("iddsi"):
        wire["iddsi"] = safety["iddsi"]
    PersonaV1.model_validate(wire)
    return {"id": row.id, **data, "persona_v1": wire}


async def owned(db: DB, persona_id: UUID, actor: Actor, lock: bool = False) -> FoodPersona:
    query = select(FoodPersona).where(
        FoodPersona.id == persona_id, FoodPersona.owner_subject_id == actor.id
    )
    row = await db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise fail(404, "PERSONA_NOT_FOUND")
    return row


async def envelope(db: DB, data: PersonaInput) -> CompiledConstraintEnvelope:
    diets = await activated_diets(db, data.linked_diet_uris)
    return compile_constraints(
        data.safety_boundaries, diets, data.flourishing_goals, data.cultural_household.dietary_laws
    )


async def save_persona(db: DB, row: FoodPersona, data: PersonaInput) -> Json:
    diets = await activated_diets(db, data.linked_diet_uris)
    data.linked_diet_uris = list(dict.fromkeys(d.canonical_uri for d in diets))
    # Validate goal targets and contract before committing, including on PATCH.
    compile_constraints(
        data.safety_boundaries, diets, data.flourishing_goals, data.cultural_household.dietary_laws
    )
    for key, value in data.model_dump(mode="json", exclude_none=True).items():
        setattr(row, key if key == "display_name" else key + "_jsonb", value)
    db.add(row)
    await db.flush()
    await db.execute(
        update(ScopedToken)
        .where(ScopedToken.persona_id == row.id, ScopedToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    view = persona_view(row)
    await db.commit()
    return view


def diet_view(row: DietProtocol) -> Json:
    protocol = DietInput.from_record(row)
    return {
        "diet_v1": diet_wire(protocol),
        "id": row.id,
        "canonical_uri": row.canonical_uri,
        **protocol.model_dump(mode="json", exclude_none=True),
    }


@router.get("/diets")
async def list_diets(
    db: DB, limit: Annotated[int, Query(ge=1, le=200)] = 50, offset: Annotated[int, Query(ge=0)] = 0
) -> list[Json]:
    rows = await db.scalars(
        select(DietProtocol).order_by(DietProtocol.slug).limit(limit).offset(offset)
    )
    return [diet_view(row) for row in rows]


@router.post("/diets", status_code=201)
async def create_diet(db: DB, actor: Actor, body: DietInput | DietProtocolV1) -> Json:
    data = body if isinstance(body, DietInput) else from_wire(body)
    await verify_governance(db, data)
    row = data.as_record()
    db.add(row)
    await db.commit()
    return diet_view(row)


@router.get("/diets/{slug}")
async def get_diet(db: DB, slug: str) -> Json:
    row = await db.scalar(select(DietProtocol).where(DietProtocol.slug == slug))
    if row is None:
        raise fail(404, "DIET_NOT_FOUND")
    return diet_view(row)


@router.post("/diets/check-conflicts")
async def check_conflicts(db: DB, actor: Actor, body: PersonaInput) -> Json:
    compiled = await envelope(db, body)
    return {"conflicts": [c.model_dump() for c in compiled.conflicts]}


@router.post("/personas", status_code=201)
async def create_persona(db: DB, actor: Actor, body: PersonaInput | WirePersona) -> Json:
    if isinstance(body, WirePersona):
        wire = body.model_dump(mode="json", exclude_none=True)
        PersonaV1.model_validate(wire)
        data = PersonaInput.model_validate(
            {
                "safety_boundaries": {
                    k: wire[k]
                    for k in ("allergies", "iddsi", "drug_nutrient_flags", "reheat_equipment")
                    if k in wire
                },
                "cultural_household": {"dietary_laws": wire["cultural_laws"]},
                **{
                    k: wire[k]
                    for k in ("linked_diet_uris", "flourishing_goals", "fhir_nutrition_order_refs")
                    if k in wire
                },
            }
        )
        persona_id = body.persona_id
    else:
        data, persona_id = body, uuid4()
    return await save_persona(db, FoodPersona(id=persona_id, owner_subject_id=actor.id), data)


@router.get("/personas/{persona_id}")
async def get_persona(db: DB, actor: Actor, persona_id: UUID) -> Json:
    return persona_view(await owned(db, persona_id, actor))


@router.patch("/personas/{persona_id}")
async def patch_persona(db: DB, actor: Actor, persona_id: UUID, body: PersonaInput) -> Json:
    row = await owned(db, persona_id, actor, lock=True)
    data = persona_data(row)
    for field in body.model_fields_set:
        value = getattr(body, field)
        if field in ("safety_boundaries", "cultural_household"):
            value = {**data[field], **value.model_dump(exclude_unset=True)}
        data[field] = value
    return await save_persona(db, row, PersonaInput.model_validate(data))


@router.post("/personas/{persona_id}/import-fhir")
async def import_fhir(db: DB, actor: Actor, persona_id: UUID, body: Json) -> Json:
    row = await owned(db, persona_id, actor, lock=True)
    links, overlay, refs = parse_nutrition_order(body)
    data = PersonaInput.model_validate(persona_data(row))
    merged = merge_rules([("persona", data.safety_boundaries), ("order", overlay)])
    merged.drug_nutrient_flags = data.safety_boundaries.drug_nutrient_flags
    data.safety_boundaries = Rules.model_validate(
        merged.model_dump(include=set(Rules.model_fields))
    )
    data.linked_diet_uris = sorted(set(data.linked_diet_uris + links))
    data.fhir_nutrition_order_refs = [
        FhirNutritionOrderRef(ref)
        for ref in sorted(set(row.fhir_nutrition_order_refs_jsonb + refs))
    ]
    return await save_persona(db, row, data)


def secret(request: Request) -> bytes:
    key = request.app.state.settings.scoped_token_secret
    if key is None or len(key.get_secret_value().encode()) < 32:
        raise fail(503, "SCOPED_TOKEN_SIGNING_KEY_REQUIRED")
    return str(key.get_secret_value()).encode()


@router.post("/personas/{persona_id}/tokens/compile")
async def compile_token(
    db: DB, actor: Actor, request: Request, persona_id: UUID, body: Scope
) -> Json:
    row = await owned(db, persona_id, actor, lock=True)
    compiled = await envelope(db, PersonaInput.model_validate(persona_data(row)))
    token, expires_at = issue_scope(
        db, row.id, compiled, secret(request), body.ttl_seconds, str(body.audience)
    )
    await db.commit()
    return {"token": token, "expires_at": expires_at, "audience": body.audience}


@router.post("/compile/evaluate")
async def evaluate(
    db: DB, actor: Actor, request: Request, client: KnownFood, body: Evaluation
) -> Json:
    _, compiled = await scoped_snapshot(db, body.token, secret(request), actor.id)
    if isinstance(body.dag_revision, UUID):
        revision = await db.get(DagRevision, body.dag_revision)
    else:
        uri, version = body.dag_revision.rsplit("@", 1)
        revision = await db.scalar(
            select(DagRevision)
            .join(RecipeDag, RecipeDag.id == DagRevision.dag_id)
            .where(RecipeDag.canonical_uri == uri, DagRevision.semver == version)
        )
    if revision is None:
        raise fail(404, "REVISION_NOT_FOUND")
    return await DagCompiler(db, client).evaluate_and_adapt(revision, compiled, body.servings)
