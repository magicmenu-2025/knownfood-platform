"""Metered clinical policy lookup, multi-diet resolution and cooked-recipe evaluation."""

from typing import Annotated, Self
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field, model_validator

from packages.core.diets.adapter import adapt_recipe_dag, evaluate_recipe
from packages.core.diets.cooked import CookingEvidence
from packages.core.diets.evaluator import MealFacts, allergen_name, evaluate_product
from packages.core.diets.fhir_r4 import (
    OrderFields,
    export_fhir_nutrition_intake,
    export_fhir_nutrition_order,
    parse_fhir_nutrition_order,
)
from packages.core.diets.registry import corpus
from packages.core.diets.solver import resolve_stack
from packages.core.enums import ApiTier
from packages.core.models.base import JSONDict
from packages.core.schemas.diets import ClinicalGovernance, KitchenMode, PatientContextDTO
from packages.core.schemas.profiles import Contract, Text
from services.api.catalog import current_form, find_product, formulation_dto
from services.api.dependencies import DB
from services.api.diet_catalog import conflicts, protocols
from services.api.routers.resolve import LineItem, candidates
from services.gateway.upstream import credentials, dag_record

router = APIRouter(prefix="/v1/diets", tags=["Diet protocols"])


class ResolveStackRequest(Contract):
    protocol_slugs: list[Text] = Field(default_factory=list, max_length=120)
    authority_profile_code: str | None = None
    patient_context: PatientContextDTO = Field(default_factory=PatientContextDTO)
    kitchen_mode: KitchenMode | None = None
    fhir_nutrition_order: JSONDict | None = None


class ProductRequest(ResolveStackRequest):
    canonical_product_id: UUID | None = None
    gtin: Annotated[str, Field(pattern=r"^(?:[0-9]{8}|[0-9]{12,14})$")] | None = None
    formulation: MealFacts | None = None

    @model_validator(mode="after")
    def one_source(self) -> Self:
        if (
            sum(v is not None for v in (self.canonical_product_id, self.gtin, self.formulation))
            != 1
        ):
            raise ValueError("Supply exactly one product ID, GTIN or formulation")
        return self


class RecipeRequest(ResolveStackRequest):
    recipe_id: str | None = None
    recipe_dag: JSONDict | None = None
    cooking_evidence: CookingEvidence = Field(default_factory=CookingEvidence)

    @model_validator(mode="after")
    def one_source(self) -> Self:
        if (self.recipe_id is None) == (self.recipe_dag is None):
            raise ValueError("Supply exactly one recipe identifier or DAG")
        return self


class IntakeReport(Contract):
    recipe_id: str | None = None
    recipe_dag: JSONDict | None = None
    cooking_evidence: CookingEvidence = Field(default_factory=CookingEvidence)
    consumed_fraction: Annotated[float, Field(ge=0, le=1)]
    food: Text


class FhirRequest(ResolveStackRequest):
    @model_validator(mode="before")
    @classmethod
    def accept_resource(cls, value: object) -> object:
        if isinstance(value, dict) and value.get("resourceType") == "NutritionOrder":
            return {"fhir_nutrition_order": value}
        return value

    fhir_nutrition_order: JSONDict
    intake: IntakeReport | None = None


def governance(rows: list[JSONDict]) -> JSONDict:
    return ClinicalGovernance(
        requires_rd_supervision=any(r["rd"] for r in rows),
        evidence_citations=[r["citation"] + " · " + r["evidence_artifact_id"] for r in rows],
        calculation_trace=["Reference lookup; no patient calculation."],
    ).model_dump()


def stack_for(db: DB, body: ResolveStackRequest, order: OrderFields | None = None) -> JSONDict:
    if body.fhir_nutrition_order is not None and order is None:
        order = parse_fhir_nutrition_order(body.fhir_nutrition_order)
    slugs = list(dict.fromkeys([*body.protocol_slugs, *(order.protocol_slugs if order else [])]))
    rows = protocols(db, slugs)
    if unknown := sorted(set(slugs) - {p["slug"] for p in rows}):
        raise ValueError("Unknown protocol(s): " + ", ".join(unknown))
    context = body.patient_context
    for code in context.allergen_kas_codes:
        allergen_name(code)
    if order:
        context = context.model_copy(
            update={
                "allergen_kas_codes": sorted(
                    set(context.allergen_kas_codes + order.allergen_kas_codes)
                )
            }
        )
        if order.order_bounds:
            rows.append(
                dict(
                    code="FHIR-R4",
                    slug="fhir-order",
                    tier=1,
                    rd=True,
                    category="CLINICAL",
                    authority=body.authority_profile_code,
                    bounds=order.order_bounds,
                    ingredient_rules=[],
                    process_rules=[],
                    drug_interactions=[],
                    citation="FHIR R4 NutritionOrder, oralDiet.nutrient",
                    evidence_artifact_id="submitted-order",
                )
            )
    stack = resolve_stack(
        rows,
        conflicts(db, slugs),
        context,
        body.authority_profile_code,
        body.kitchen_mode or context.kitchen_mode,
    )
    stack["coding_tags"] = [
        {
            "system": "http://www.ama-assn.org/go/cpt"
            if field == "billing" and code.isdecimal()
            else system,
            "code": code,
        }
        for field, system in (
            ("icd10", "http://hl7.org/fhir/sid/icd-10-cm"),
            ("billing", "https://www.cms.gov/Medicare/Coding/HCPCSReleaseCodeSets"),
        )
        for code in sorted({c for r in rows for c in r.get(field, [])})
    ]
    return stack


@router.get("")
def directory(
    db: DB,
    category: str | None = None,
    precedence_tier: int | None = None,
    pedigree_tier: str | None = None,
    authority_profile: str | None = None,
    kitchen_mode: KitchenMode = "home",
) -> JSONDict:
    rows = [
        r
        for r in protocols(db)
        if (not category or r["category"] == category)
        and (precedence_tier is None or r["tier"] == precedence_tier)
        and (not pedigree_tier or r["pedigree"] == pedigree_tier)
        and (
            not authority_profile
            or r["authority"] == authority_profile
            or any(b["profile"] == authority_profile for b in r["bounds"])
        )
    ]
    return dict(
        items=[
            {
                k: r[k]
                for k in (
                    "slug",
                    "code",
                    "display_name",
                    "category",
                    "tier",
                    "authority",
                    "pedigree",
                    "modifier",
                )
            }
            for r in rows
        ],
        kitchen_mode=kitchen_mode,
        authority_divergence=corpus()["divergence"],
        clinical_governance=governance(rows),
    )


@router.get("/{slug}")
def detail(slug: str, db: DB, kitchen_mode: KitchenMode = "home") -> JSONDict:
    rows = protocols(db, [slug])
    if not rows:
        raise HTTPException(404, "Unknown diet protocol")
    return {
        **rows[0],
        "kitchen_mode": kitchen_mode,
        "authority_divergence": corpus()["divergence"],
        "clinical_governance": governance(rows),
    }


@router.post("/resolve-stack")
@router.post("/check-conflicts")
def resolve(body: ResolveStackRequest, db: DB) -> JSONDict:
    return stack_for(db, body)


@router.post("/evaluate-product")
def product(body: ProductRequest, db: DB) -> JSONDict:
    stack = stack_for(db, body)
    facts = body.formulation
    if facts is None:
        if body.gtin:
            hits = candidates(db, LineItem(gtin=body.gtin))
            if len(hits) != 1:
                raise HTTPException(404, "No unique active product for GTIN")
            sku = hits[0][0]
        else:
            sku = find_product(db, str(body.canonical_product_id))
        if sku.item_domain.value.startswith("non_food"):
            raise ValueError("Diet evaluation requires an edible product")
        row = current_form(db, sku.id)
        facts = MealFacts()
        if row:
            f = formulation_dto(db, row)
            n = f.nutrition_jsonb.per_serving.model_dump()
            aliases = {
                "calories": "energy_kcal",
                "fat_g": "total_fat_g",
                "carbs_g": "total_carb_g",
                "fiber_g": "total_fiber_g",
                "added_sugars_g": "added_sugar_g",
            }
            for old, new in aliases.items():
                n[new] = n.pop(old, None)
            if n.get("vitamin_d_mcg") is not None:
                n["vitamin_d_iu"] = 40 * n["vitamin_d_mcg"]
            kcal = f.nutrition_jsonb.per_100g.calories
            n["energy_density_kcal_per_g"] = kcal / 100 if kcal is not None else None
            # A single, unblended root and a gram-labelled serving give an explicit mass basis.
            serving = f.packaging_hierarchy_jsonb.case
            unit = serving.inner_pack.consumer_unit if serving and serving.inner_pack else None
            portion = unit.serving if unit else None
            roots = f.ingredient_ids()
            if len(f.ingredient_nodes) == 1 and len(roots) == 1 and portion and portion.unit == "g":
                compounds = f.ingredient_nodes[0].diet_compounds_jsonb
                if compounds is not None:
                    for key, value in compounds.bioactives_per_100g.model_dump().items():
                        if value is not None and key.endswith(("_mg", "_ug")):
                            n[key] = value * portion.quantity / 100
                    leucine = compounds.amino_acids.leucine_mg_per_100g
                    if leucine is not None:
                        n["leucine_g"] = leucine * portion.quantity / 100000
            facts = MealFacts(
                nutrients=n,
                source=str(row.source_evidence_id or row.id),
                ingredient_statement_raw=f.ingredient_statement_raw,
                ingredient_names=[i.name for i in f.ingredient_nodes],
                assessments=f.allergen_assessments,
            )
    return {**evaluate_product(facts, stack), "kitchen_mode": stack["kitchen_mode"]}


async def recipe_data(body: RecipeRequest, request: Request) -> JSONDict:
    if body.recipe_dag is not None:
        return body.recipe_dag
    record, _ = await dag_record(str(body.recipe_id), credentials(request))
    revision = record["revision"]
    return dict(revision.get("graph", revision))


@router.post("/evaluate-recipe")
async def recipe(body: RecipeRequest, request: Request, db: DB) -> JSONDict:
    return evaluate_recipe(
        await recipe_data(body, request), stack_for(db, body), body.cooking_evidence
    )


@router.post("/adapt-recipe")
async def adapt(body: RecipeRequest, request: Request, db: DB) -> JSONDict:
    return adapt_recipe_dag(
        await recipe_data(body, request), stack_for(db, body), body.cooking_evidence
    )


@router.post("/fhir/nutrition-order")
async def fhir(
    body: FhirRequest, request: Request, db: DB, kitchen_mode: KitchenMode | None = None
) -> JSONDict:
    if kitchen_mode is not None:
        if body.kitchen_mode is not None and body.kitchen_mode != kitchen_mode:
            raise ValueError("Conflicting kitchen modes")
        body = body.model_copy(update={"kitchen_mode": kitchen_mode})
    if (
        body.kitchen_mode or body.patient_context.kitchen_mode
    ) != "commercial" or request.state.principal.tier == ApiTier.FREE:
        raise HTTPException(403, "Commercial mode and a paid plan are required")
    order = parse_fhir_nutrition_order(body.fhir_nutrition_order)
    stack = stack_for(db, body, order)
    out = {**stack, "nutrition_order_r4": export_fhir_nutrition_order(stack, order)}
    if body.intake:
        facts = stack
        if body.intake.recipe_dag is not None or body.intake.recipe_id is not None:
            recipe_request = RecipeRequest(
                recipe_id=body.intake.recipe_id,
                recipe_dag=body.intake.recipe_dag,
                cooking_evidence=body.intake.cooking_evidence,
            )
            facts = {
                **evaluate_recipe(
                    await recipe_data(recipe_request, request), stack, body.intake.cooking_evidence
                ),
                "coding_tags": stack["coding_tags"],
            }
        out["nutrition_intake_r5"] = export_fhir_nutrition_intake(
            facts, body.intake.consumed_fraction, order.patient_reference, body.intake.food
        )
    return out
