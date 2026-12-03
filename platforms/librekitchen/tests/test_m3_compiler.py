import asyncio
import json
import secrets
import time
from copy import deepcopy
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi import HTTPException
from pydantic import SecretStr
from sqlalchemy import inspect, select, text
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import command
from app.db.models import DietProtocol
from app.services.diet_service import DietInput, verify_governance
from app.services.fhir_adapter import DIET, SNOMED
from app.services.token_service import PrivacyLeakError, mint_token, verify_token
from openfood_schemas.product import AllergenState
from openfood_schemas.validation import validate_payload
from scripts.demo_m3 import clinical_demo_client
from scripts.seed_m2 import CHICKEN, seed
from scripts.seed_m3_diets import definitions, seed_diets

DIABETIC = "lk:diet:fimc-diabetic-friendly@1.0.0"
HEART = "lk:diet:fimc-heart-healthy@1.0.0"
RENAL = "lk:diet:fimc-renal-eskd@1.0.0"
BOWL = f"lk:dag:{CHICKEN}@1.0.0"
SEVERE = {"allergen": "tree_nuts", "cross_contact_zero": True}


def test_migration_roundtrip(migration_db):
    cfg = Config("alembic.ini")
    cfg.attributes["database_url"] = migration_db

    async def tables():
        engine = create_async_engine(migration_db)
        try:
            async with engine.connect() as conn:
                version = int(await conn.scalar(text("show server_version_num")))
                assert 160000 <= version < 170000
                return set(await conn.run_sync(lambda sync: inspect(sync).get_table_names()))
        finally:
            await engine.dispose()

    command.upgrade(cfg, "0001")
    old = asyncio.run(tables())
    command.upgrade(cfg, "0002")
    assert asyncio.run(tables()) - old == {"diet_protocols", "food_personas", "scoped_tokens"}
    command.downgrade(cfg, "0001")
    assert asyncio.run(tables()) == old
    command.upgrade(cfg, "head")
    command.check(cfg)


@pytest.fixture
async def kitchen(harness, make_key):
    app, http, _ = harness
    app.state.settings.scoped_token_secret = SecretStr(secrets.token_hex(32))
    app.state.knownfood = clinical_demo_client()
    _, auth = await make_key("M3 maintainer")
    await seed(app.state.settings, True, auth["X-API-Key"])
    async with app.state.sessions.begin() as db:
        await seed_diets(db)
        await seed_diets(db)
        for row in await db.scalars(select(DietProtocol).where(DietProtocol.slug.like("fimc-%"))):
            await verify_governance(db, DietInput.from_record(row))
    return app, http, auth


async def post(http, url, auth, body):
    response = await http.post(url, headers=auth, json=body)
    assert response.is_success, response.text
    return response.json()


async def persona_token(http, auth, links, rules, **scope):
    person = await post(
        http, "/v1/personas", auth, {"linked_diet_uris": links, "safety_boundaries": rules}
    )
    route = f"/v1/personas/{person['id']}"
    token = await post(http, route + "/tokens/compile", auth, scope)
    return route, token["token"]


async def evaluate(http, auth, token, servings=1):
    return await post(
        http,
        "/v1/compile/evaluate",
        auth,
        {"dag_revision": BOWL, "token": token, "servings": servings},
    )


def coding(system, code):
    return {"coding": [{"system": system, "code": code}]}


async def test_order_import_and_private_scope(kitchen, make_key, monkeypatch):
    app, http, auth = kitchen
    receiver, other = await make_key("Kitchen")
    person = await post(http, "/v1/personas", auth, {"display_name": "Private name"})
    route = f"/v1/personas/{person['id']}"
    assert (await http.get(route)).status_code == 401
    assert (await http.get(route, headers=other)).status_code == 404
    order = {
        "resourceType": "NutritionOrder",
        "id": "private-order",
        "patient": {"display": "Private name", "reference": "Patient/private"},
        "text": {"div": "Private diagnosis E11.9"},
        "oralDiet": {
            "type": [coding(SNOMED, "160670007")],
            "nutrient": [
                {"modifier": coding(SNOMED, "39972003"), "amount": {"value": 2, "unit": "g"}}
            ],
            "texture": [{"modifier": coding("https://iddsi.org", "SB6")}],
        },
        "foodPreferenceModifier": [coding(DIET, "halal")],
        "excludeFoodModifier": [coding(SNOMED, "227493005")],
    }
    imported = await post(http, route + "/import-fhir", auth, order)
    validate_payload("librekitchen/persona", imported["persona_v1"])
    assert imported["linked_diet_uris"] == [DIABETIC]
    assert imported["fhir_nutrition_order_refs"] == ["NutritionOrder/private-order"]
    token = (
        await post(
            http, route + "/tokens/compile", auth, {"audience": str(receiver), "ttl_seconds": 100}
        )
    )["token"]
    key = app.state.settings.scoped_token_secret.get_secret_value().encode()
    payload = verify_token(token, key)
    validate_payload("librekitchen/persona", payload)
    assert payload["per_meal_nutrient_envelope"]["sodium_mg"] == {"maximum": 700}
    assert payload["daily_nutrient_envelope"]["sodium_mg"] == {"maximum": 2000}
    assert payload["allergen_exclusions"] == [SEVERE]
    assert payload["iddsi"] == {"food_level": 6}
    assert payload["cultural_laws"] == ["HALAL"]
    for field in (
        "icd10",
        "snomed_diagnosis_text",
        "patient_name",
        "mrn",
        "dob",
        "email",
        "owner_subject_id",
        "fhir_nutrition_order_refs",
        "diagnosis",
    ):
        assert field not in json.dumps(payload)
        with pytest.raises(PrivacyLeakError):
            mint_token(
                {**payload, "nested": [{"deeper": {field: "private"}}]}, key, int(time.time()) + 60
            )
    assert all(
        v not in json.dumps(payload)
        for v in ("E11.9", "160670007", "Private", "private", "diabetic", person["id"])
    )
    with pytest.raises(ValueError):
        mint_token({**payload, "unknown_field": True}, key, int(time.time()) + 60)
    with pytest.raises(ValueError):
        verify_token(token + "a", key)
    with monkeypatch.context() as clock:
        clock.setattr(time, "time", lambda: int(token.split(".")[1]))
        with pytest.raises(ValueError):
            verify_token(token, key)
    body = {"token": token, "dag_revision": BOWL}
    assert (await http.post("/v1/compile/evaluate", headers=auth, json=body)).status_code == 401
    assert (await http.post("/v1/compile/evaluate", headers=other, json=body)).is_success
    assert (await http.patch(route, json={"display_name": "Updated"}, headers=auth)).is_success
    assert (await http.post("/v1/compile/evaluate", headers=other, json=body)).status_code == 401


async def test_governance_at_publication_and_activation(kitchen):
    app, http, auth = kitchen
    for slug in ("fimc-heart-healthy", "flourishing-anti-inflammatory"):
        assert (await http.get(f"/v1/diets/{slug}")).is_success
    published = (await http.get("/v1/diets")).json()
    assert len(published) >= 5
    for diet in published:
        validate_payload("librekitchen/diet", diet["diet_v1"])
    clinical, *_, flourishing = definitions()
    for update in (
        {"attestations": []},
        {"trust_tier": 2},
        {"citations": []},
        {"title": "Altered protocol"},
        {"slug": "forged"},
    ):
        response = await http.post("/v1/diets", headers=auth, json={**clinical, **update})
        assert response.status_code == 422
    del flourishing["evidence_grade"]
    assert (await http.post("/v1/diets", headers=auth, json=flourishing)).status_code == 422
    async with app.state.sessions() as db:
        record = await db.scalar(select(DietProtocol).where(DietProtocol.slug == clinical["slug"]))
        record.title = "Altered since publication"
        await db.flush()
        with pytest.raises(HTTPException) as error:
            await verify_governance(db, DietInput.from_record(record))
        assert error.value.status_code == 422
        await db.rollback()


async def test_combined_fimc_allergy_adapts_and_scales(kitchen):
    _, http, auth = kitchen
    _, token = await persona_token(
        http, auth, [DIABETIC, HEART], {"allergies": [SEVERE], "reheat_equipment": ["MICROWAVE"]}
    )
    result = await evaluate(http, auth, token, 2)
    assert result["status"] == "ADAPTED_COMPLIANT", result
    assert [s["to_concept_uri"] for s in result["applied_substitutions"]] == ["kf:concept:pepitas"]
    assert result["allergens"]["tree_nuts"] == "FREE_FROM"
    checks = result["nutrient_check_table"]
    assert checks.keys() == {
        "protein_g",
        "carbs_g",
        "fiber_g",
        "added_sugars_g",
        "saturated_fat_g",
        "sodium_mg",
    }
    assert all(row["passed"] for row in checks.values())
    assert 45 <= checks["carbs_g"]["actual"] <= 60
    nodes = result["adapted_dag_json"]["nodes"]
    assert (
        next(n for n in nodes if n["type"] == "CONSUMPTION")["hardware_capability"] == "MICROWAVE"
    )
    sourcing = {row["concept_uri"]: row for row in result["sourcing_requirements"]}
    assert "kf:concept:almonds" not in sourcing
    assert sourcing["kf:concept:pepitas"] == {
        "concept_uri": "kf:concept:pepitas",
        "quantity_si": 20,
        "unit_si": "g",
        "required_free_from_allergens": ["tree_nuts"],
        "banned_additives": ["artificial_sweeteners", "hfcs", "trans_fat"],
    }
    assert sourcing["kf:concept:orange-juice"]["quantity_si"] == 75
    _, token = await persona_token(http, auth, [], {"reheat_equipment": ["OVEN"]})
    assert (await evaluate(http, auth, token))["status"] == "INCOMPATIBLE"


@pytest.mark.parametrize("state", ["CONTAINS", "MAY_CONTAIN", "UNKNOWN", None])
async def test_severe_allergy_rejects_unverified_swap(kitchen, state):
    app, http, auth = kitchen
    nuts = app.state.knownfood.concepts["kf:concept:pepitas"].intrinsic_allergens
    nuts.tree_nuts = AllergenState(state) if state else None
    _, token = await persona_token(http, auth, [], {"allergies": [SEVERE]})
    assert (await evaluate(http, auth, token))["status"] == "INCOMPATIBLE"


@pytest.mark.parametrize(("level", "size"), [(6, 15), (5, 4), (4, None)])
async def test_renal_phosphate_swap_and_texture(kitchen, level, size):
    _, http, auth = kitchen
    _, token = await persona_token(http, auth, [RENAL], {"iddsi": {"food_level": level}})
    result = await evaluate(http, auth, token)
    if size is None:
        assert "puree_blend_required" in result["violations"]
        assert result["status"] == "INCOMPATIBLE"
        return
    assert result["status"] == "ADAPTED_COMPLIANT", result
    assert (
        result["applied_substitutions"][0]["to_concept_uri"]
        == "kf:concept:low-sodium-chicken-stock"
    )
    assert {"node_id": "roast", "max_particle_size_mm": size} in result["iddsi_modifications"]
    roast = next(n for n in result["adapted_dag_json"]["nodes"] if n["node_id"] == "roast")
    assert roast["exit_criteria"] == {"min_internal_temp_c": 74, "max_particle_size_mm": size}
    assert all(
        "phosphate_additives" in r["banned_additives"] for r in result["sourcing_requirements"]
    )


async def test_conflict_keeps_exact_provenance_server_side(kitchen):
    app, http, auth = kitchen
    keto = deepcopy(definitions()[-1])
    keto.update(
        slug="strict-keto-" + uuid4().hex,
        rules={"per_meal_nutrient_envelope": {"carbs_g": {"maximum": 20}}},
    )
    uri = (await post(http, "/v1/diets", auth, keto))["canonical_uri"]
    expected = [
        {
            "nutrient": "carbs_g",
            "min_source": DIABETIC,
            "min_value": 45,
            "max_source": uri,
            "max_value": 20,
            "unit": "g",
        }
    ]
    body = {"linked_diet_uris": [DIABETIC, uri]}
    assert (await post(http, "/v1/diets/check-conflicts", auth, body))["conflicts"] == expected
    _, token = await persona_token(http, auth, body["linked_diet_uris"], {})
    key = app.state.settings.scoped_token_secret.get_secret_value().encode()
    payload = verify_token(token, key)
    assert payload["conflicts"] == [
        {"dimension": "NUTRIENT", "resolution": "REVIEW_REQUIRED", "nutrient": "carbs_g"}
    ]
    assert "diabetic" not in json.dumps(payload)
    result = await evaluate(http, auth, token)
    assert result["status"] == "NEEDS_RD_REVIEW"
    assert result["conflicts"] == expected
    assert result["adapted_dag_json"] is None


async def test_flourishing_rules_and_missing_registry_evidence(kitchen):
    app, http, auth = kitchen
    _, token = await persona_token(http, auth, ["lk:diet:flourishing-anti-inflammatory@1.0.0"], {})
    for profile in app.state.knownfood.profiles.values():
        profile.upf_score = 1
        profile.omega3_mg_per_100g = 200
    result = await evaluate(http, auth, token)
    assert result["status"] == "COMPLIANT"
    assert result["nutrient_check_table"]["omega3_mg"]["actual"] >= 500
    app.state.knownfood.profiles["kf:concept:chicken-thigh"].omega3_mg_per_100g = None
    result = await evaluate(http, auth, token)
    assert result["status"] == "NEEDS_RD_REVIEW"
    assert result["nutrient_check_table"]["omega3_mg"]["actual"] is None
    _, gut = await persona_token(http, auth, ["lk:diet:flourishing-gut-diversity@1.0.0"], {})
    result = await evaluate(http, auth, gut)
    assert "plant_diversity" in result["violations"]
    assert "weekly_plant_history_required" in result["review_reasons"]


async def test_substitution_search_prefers_verified_edge_then_fidelity(kitchen):
    app, http, auth = kitchen
    from scripts.seed_m2 import ingredient, precedes, serves, substitute

    # Three safe alternatives for the same unsafe slot. The best verified alternative wins.
    for slug in ("pepitas", "farro", "thyme"):
        app.state.knownfood.concepts[
            f"kf:concept:{slug}"
        ].intrinsic_allergens.tree_nuts = AllergenState.free_from
    nodes = [ingredient(slug, 20) for slug in ("almonds", "pepitas", "farro", "thyme")]
    edges = [precedes("almonds", "serve")]
    for name, rd, score in (("thyme", False, 1), ("pepitas", True, 0.9), ("farro", True, 0.5)):
        edges.append(
            {**substitute(name, "almonds", ""), "rd_verified": rd, "culinary_fidelity_score": score}
        )
    revision = await post(
        http,
        "/v1/dags",
        auth,
        {
            "slug": "rank-" + uuid4().hex,
            "title": "Rank substitutes",
            "base_servings": 1,
            "graph": {"nodes": nodes + [serves(servings=1)], "edges": edges},
        },
    )
    _, token = await persona_token(http, auth, [], {"allergies": [SEVERE]})
    result = await post(
        http,
        "/v1/compile/evaluate",
        auth,
        {"token": token, "dag_revision": revision["revision"]["id"]},
    )
    assert result["status"] == "ADAPTED_COMPLIANT"
    assert result["applied_substitutions"][0]["to_concept_uri"] == "kf:concept:pepitas"
