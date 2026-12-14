"""Exercise the five published policy examples through authenticated HTTP and PostgreSQL."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from packages.core.diets.evaluator import FODMAP_CLASSES
from packages.core.diets.fhir_r4 import (
    BOUND,
    KAS,
    LOINC,
    SCT,
    UCUM,
    concept,
    parse_fhir_nutrition_order,
)
from packages.core.enums import ApiTier
from packages.core.models import ApiKey
from services.api.auth.meter import key_hash
from services.api.main import create_app
from services.pipelines.seed_diets import seed_diets
from tests.integration.conftest import disposable_database, migrate


@pytest.fixture(scope="module")
def api():
    with disposable_database() as url:
        migrate(url, "upgrade", "head")
        engine = create_engine(url)
        try:
            with Session(engine) as db, db.begin():
                seed_diets(db)
                db.add(
                    ApiKey(
                        key_hash=key_hash("diet-dev"),
                        prefix="diet",
                        tier=ApiTier.DEV,
                        monthly_quota=2000,
                        rate_limit_rpm=300,
                    )
                )
            with TestClient(create_app(engine), headers={"X-API-Key": "diet-dev"}) as client:
                yield client
        finally:
            engine.dispose()


def post(api, route, slugs, **body):
    response = api.post("/v1/diets/" + route, json={"protocol_slugs": slugs, **body})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["clinical_governance"]["evidence_citations"]
    return result


def bound(stack, key, scope="PER_DAY", period=""):
    return next(
        b for b in stack["bounds"] if (b["key"], b["scope"], b["period"]) == (key, scope, period)
    )


def blockers(result):
    return {(r["rule"], r["status"]) for r in result["blocking_reasons"]}


def test_renal_and_heart_failure_override_glp1(api):
    slugs = ["glp1-phase-b-active-loss", "t2d", "ckd-stage-3-5-nd", "heart-failure"]
    stack = post(api, "resolve-stack", slugs, patient_context={"reference_body_weight_kg": 70})
    protein = bound(stack, "protein_g")
    assert (protein["min"], protein["max"], protein["classification"]) == (
        56,
        70,
        "HARD_INFEASIBILITY",
    )
    assert bound(stack, "fluid_ml")["max"] == 1500
    assert bound(stack, "fluid_ml")["classification"] == "HARD_INFEASIBILITY"
    assert bound(stack, "sodium_mg")["max"] == 1500
    assert {"has_inorganic_phosphate_additive", "has_kcl_salt_substitute"} <= {
        r["target"] for r in stack["constraints"]
    }
    assert stack["clinical_governance"]["requires_rd_supervision"]
    assert any(c.get("winner") == "ckd-stage-3-5-nd" for c in stack["conflicts"])


def potato_graph(*ops):
    nodes = [
        dict(
            node_id="potato",
            type="INGREDIENT",
            concept_uri="kf:concept:potato",
            quantity=100,
            si_unit="g",
        )
    ]
    nodes.extend(dict(node_id=f"p{i}", type="PROCESS", uo_id=op) for i, op in enumerate(ops))
    nodes.append(dict(node_id="plate", type="CONSUMPTION", servings=1))
    return dict(
        nodes=nodes,
        edges=[
            dict(from_node_id=a["node_id"], to_node_id=b["node_id"], type="PRECEDES")
            for a, b in zip(nodes, nodes[1:], strict=False)
        ],
    )


def test_pureed_renal_kosher_peanut(api):
    slugs = ["iddsi-level-4-pureed", "renal-eskd-hd", "kosher"]
    context = {"reference_body_weight_kg": 70, "allergen_kas_codes": ["KAS-001"]}
    stack = post(api, "resolve-stack", slugs, patient_context=context)
    assert bound(stack, "protein_g")["min"] == 84
    assert any(r["target"] == "iddsi_test_level_4" and r["tier"] == 1 for r in stack["constraints"])
    result = post(
        api,
        "evaluate-product",
        slugs,
        patient_context=context,
        formulation={
            "ingredient_statement_raw": "Chicken, dairy creamer",
            "source": "test kitchen",
        },
    )
    assert {
        ("peanuts", "UNKNOWN"),
        ("iddsi_test_level_4", "UNKNOWN"),
        ("meat_with_dairy", "NON_COMPLIANT"),
    } <= blockers(result)
    variant = post(api, "adapt-recipe", slugs, recipe_dag=potato_graph(), patient_context=context)
    assert [n["uo_id"] for n in variant["variant"]["nodes"] if n["type"] == "PROCESS"] == [
        "UO-15",
        "UO-15",
        "UO-29",
    ]
    assert ("iddsi_test_level_4", "UNKNOWN") in blockers(variant["after"])


def test_pregnancy_gdm_celiac_vegetarian(api):
    slugs = ["pregnancy-lactation", "gdm", "celiac", "lacto-ovo-vegetarian"]
    stack = post(api, "resolve-stack", slugs)
    assert {r["target"] for r in stack["constraints"]} >= {
        "raw_sprouts",
        "unpasteurized_dairy",
        "bedtime_snack",
        "gluten",
    }
    assert [bound(stack, k)["min"] for k in ("total_carb_g", "iron_mg", "choline_mg")] == [
        175,
        27,
        450,
    ]
    breakfast = bound(stack, "total_carb_g", "PER_MEAL", "breakfast")
    assert (breakfast["min"], breakfast["max"]) == (15, 30)
    assert bound(stack, "total_carb_g", "PER_MEAL", "bedtime")["min"] == 15
    result = post(api, "evaluate-product", slugs, formulation={"nutrients": {"gluten_ppm": 20}})
    assert {("gluten_ppm", "NON_COMPLIANT"), ("gluten", "UNKNOWN")} <= blockers(result)


def test_vegan_endurance_fodmap_serving_stack(api):
    slugs = ["ibs-low-fodmap-phase-1", "vegan", "sports-endurance"]
    stack = post(api, "resolve-stack", slugs)
    assert any(c["kind"] == "SOFT_TENSION" for c in stack["conflicts"])
    assert stack["clinical_governance"]["requires_rd_supervision"]
    measured = {k: 0.0 for k in FODMAP_CLASSES}
    measured["fructans"] = 0.6
    facts = {
        "source": "synthetic assay",
        "fodmap_servings": [measured, dict(measured)],
        "fodmap_limits_g": dict.fromkeys(FODMAP_CLASSES, 1),
    }
    assert ("fodmap_stacking", "NON_COMPLIANT") in blockers(
        post(api, "evaluate-product", slugs, formulation=facts)
    )
    facts["fodmap_servings"][0].pop("mannitol")
    missing = post(api, "evaluate-product", slugs, formulation=facts)
    assert missing["compatibility_status"] == "UNKNOWN"
    assert ("fodmap_stacking", "UNKNOWN") in blockers(missing)


def test_warfarin_heart_failure_offramp(api):
    slugs = ["drug-warfarin", "heart-failure", "glp1-phase-d-off-ramp"]
    context = {"daily_vit_k_target_ug": 100}
    stack = post(api, "resolve-stack", slugs, patient_context=context)
    vitamin_k = bound(stack, "vitamin_k1_ug")
    assert (vitamin_k["min"], vitamin_k["max"]) == (85, 115)
    assert [bound(stack, k)["max"] for k in ("sodium_mg", "fluid_ml")] == [1500, 1500]
    assert any(c.get("winner") == "drug-warfarin" for c in stack["conflicts"])
    result = post(
        api,
        "evaluate-product",
        slugs,
        patient_context=context,
        formulation={"daily_totals": {"vitamin_k1_ug": 0}},
    )
    assert ("vitamin_k1_ug", "NON_COMPLIANT") in blockers(result)


def test_cooked_leaching_concentration_frying(api):
    ing = {
        "potato": {
            "source": "synthetic assay",
            "per_100g": {"potassium_mg": 100, "sodium_mg": 100},
            "concept_uri": "kf:concept:potato",
            "ingredient_statement_raw": "potato",
        }
    }
    cooked = post(
        api,
        "evaluate-recipe",
        ["heart-failure"],
        recipe_dag=potato_graph("UO-15", "UO-20"),
        cooking_evidence={
            "ingredients": ing,
            "processes": {
                "p0": {
                    "source": "potato, pared, boiled, drained",
                    "output_mass_g": 80,
                    "retention_code": "3308",
                },
                "p1": {"source": "scale", "output_mass_g": 60},
            },
        },
    )
    nutrition = cooked["cooked_nutrition"]
    assert nutrition["per_serving"]["potassium_mg"] == 90
    assert nutrition["per_100g"]["sodium_mg"] > 100
    fried = post(
        api,
        "evaluate-recipe",
        ["glp1-mod-nausea", "gastroparesis"],
        recipe_dag=potato_graph("UO-10"),
        cooking_evidence={
            "ingredients": ing,
            "processes": {
                "p0": {
                    "source": "batch assay",
                    "output_mass_g": 85,
                    "absorbed_oil_g": 8,
                    "retained_before_oil": {"total_fat_g": 5, "energy_kcal": 75},
                }
            },
        },
    )
    assert fried["cooked_nutrition"]["per_serving"]["total_fat_g"] == 13
    assert ("UO-10", "NON_COMPLIANT") in blockers(fried)


@pytest.mark.parametrize(
    ("slug", "statement", "target", "context"),
    [
        ("drug-acei-arb", "Salt substitute (potassium chloride)", "has_kcl_salt_substitute", {}),
        (
            "ckd-stage-3-5-nd",
            "Mozzarella, sodium phosphate",
            "has_inorganic_phosphate_additive",
            {},
        ),
        ("infants-pediatrics", "Yogurt and honey", "honey", {"age_years": 0.7}),
        ("drug-cyp3a4", "Grapefruit juice", "grapefruit", {}),
    ],
)
def test_ingredient_hazards(api, slug, statement, target, context):
    result = post(
        api,
        "evaluate-product",
        [slug],
        patient_context=context,
        formulation={"ingredient_statement_raw": statement},
    )
    assert (target, "NON_COMPLIANT") in blockers(result)
    assert (target, "UNKNOWN") in blockers(
        post(api, "evaluate-product", [slug], patient_context=context, formulation={})
    )


@pytest.mark.parametrize(
    ("tool", "args", "path"),
    [
        (
            "resolve_diet_stack",
            {"protocol_slugs": ["vegan"], "authority_profile": "US_FED_DGA_2025"},
            "resolve-stack",
        ),
        (
            "score_glp1_compatibility",
            {"product_id_or_gtin": "00000000000000", "phase_slug": "glp1-phase-b-active-loss"},
            "evaluate-product",
        ),
        (
            "evaluate_recipe_for_clinical_stack",
            {"recipe_slug_or_dag": potato_graph(), "protocol_slugs": ["vegan"]},
            "evaluate-recipe",
        ),
        (
            "adapt_recipe_dag_for_diet",
            {"recipe_slug_or_dag": potato_graph(), "protocol_slugs": ["renal-eskd-hd"]},
            "adapt-recipe",
        ),
    ],
)
def test_mcp_delegates_to_metered_rest(api, monkeypatch, tool, args, path):
    import json

    from services.gateway import mcp
    from services.gateway.main import app as gateway

    async def via_test_transport(owner, method, route, headers, payload):
        assert (owner, method, route, headers["X-API-Key"]) == (
            "food",
            "POST",
            "/v1/diets/" + path,
            "diet-dev",
        )
        return api.post(route, headers=headers, json=payload)

    monkeypatch.setattr(mcp, "call", via_test_transport)
    response = TestClient(gateway).post(
        "/mcp",
        headers={"X-API-Key": "diet-dev"},
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": args},
        },
    )
    result = response.json()["result"]
    assert result["isError"] == (path == "evaluate-product")
    assert "clinical_governance" in json.loads(result["content"][0]["text"])


def test_individualized_metabolic_orders(api):
    missing = post(
        api, "evaluate-product", ["pku"], formulation={"daily_totals": {"phenylalanine_mg": 250}}
    )
    assert ("prescribed_phenylalanine_ceiling", "UNKNOWN") in blockers(missing)
    known = post(
        api,
        "evaluate-product",
        ["pku"],
        patient_context={"prescribed_phenylalanine_mg_day": 200},
        formulation={"daily_totals": {"phenylalanine_mg": 250}},
    )
    assert ("phenylalanine_mg", "NON_COMPLIANT") in blockers(known)
    ratio = post(
        api,
        "evaluate-product",
        ["epilepsy-ketogenic"],
        patient_context={"prescribed_ketogenic_ratio": 4},
        formulation={"nutrients": {"total_fat_g": 15, "total_carb_g": 3, "protein_g": 2}},
    )
    assert ("ketogenic_ratio", "NON_COMPLIANT") in blockers(ratio)
    assert ("prescribed_bcaa_ceilings", "UNKNOWN") in blockers(
        post(api, "evaluate-product", ["msud"], formulation={})
    )
    assert ("galactose_g", "NON_COMPLIANT") in blockers(
        post(
            api, "evaluate-product", ["galactosemia"], formulation={"nutrients": {"galactose_g": 2}}
        )
    )


def test_exact_r2_yield(api):
    graph = potato_graph("UO-09")
    graph["nodes"][0]["concept_uri"] = "kf:concept:ground-beef"
    result = post(
        api,
        "evaluate-recipe",
        ["heart-failure"],
        recipe_dag=graph,
        cooking_evidence={
            "ingredients": {
                "potato": {
                    "source": "synthetic 100g patty",
                    "per_100g": {"sodium_mg": 50},
                    "concept_uri": "kf:concept:ground-beef",
                }
            },
            "processes": {
                "p0": {
                    "source": "R2 beef low fat patty",
                    "yield_ndb": "23563",
                    "yield_method": "Broiled or Grilled",
                }
            },
        },
    )
    assert result["cooked_nutrition"]["cooked_mass_g"] == 73
    assert result["cooked_nutrition"]["per_serving"]["sodium_mg"] is None


def test_fhir_order_and_intake(api):
    order = {
        "resourceType": "NutritionOrder",
        "status": "active",
        "intent": "order",
        "dateTime": "2026-12-14T10:00:00Z",
        "patient": {"reference": "Patient/synthetic"},
        "oralDiet": {
            "type": [concept(SCT, "1151000175103")],
            "nutrient": [
                {
                    "modifier": concept(LOINC, "9092-8"),
                    "amount": {"value": 1450, "system": UCUM, "code": "mg/d"},
                    "extension": [{"url": BOUND, "valueCode": "max"}],
                }
            ],
        },
        "excludeFoodModifier": [concept(KAS, "KAS-001")],
    }
    result = post(
        api,
        "fhir/nutrition-order",
        [],
        kitchen_mode="commercial",
        fhir_nutrition_order=order,
        intake={
            "consumed_fraction": 0.75,
            "food": "Synthetic meal",
            "recipe_dag": potato_graph(),
            "cooking_evidence": {
                "ingredients": {
                    "potato": {
                        "source": "synthetic label",
                        "concept_uri": "kf:concept:potato",
                        "per_100g": {"sodium_mg": 100},
                    }
                }
            },
        },
    )
    assert bound(result, "sodium_mg")["max"] == 1450
    raw = api.post("/v1/diets/fhir/nutrition-order?kitchen_mode=commercial", json=order)
    assert raw.status_code == 200 and raw.json()["kitchen_mode"] == "commercial"
    reread = parse_fhir_nutrition_order(result["nutrition_order_r4"])
    assert reread.protocol_slugs == ["dash-standard"] and reread.allergen_kas_codes == ["peanuts"]
    intake = result["nutrition_intake_r5"]
    assert (
        intake["resourceType"] == "NutritionIntake"
        and intake["consumedItem"][0]["amount"]["value"] == 75
    )
    assert intake["ingredientLabel"][0]["amount"]["value"] == 75
    assert (
        api.post("/v1/diets/fhir/nutrition-order", json={"fhir_nutrition_order": order}).status_code
        == 403
    )
