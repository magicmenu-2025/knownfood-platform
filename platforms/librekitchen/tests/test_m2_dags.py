import asyncio
import base64
from copy import deepcopy
from uuid import UUID, uuid4

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from sqlalchemy import update

from app.config import Settings
from app.db.models import ApiKey, DagRevision, TrustAttestation
from app.middleware.metering import ApiTier
from app.services.dag_models import Graph
from app.services.trust_service import TrustService, signature_payload
from openfood_schemas.product import AllergenState
from scripts.seed_m2 import (
    CHICKEN,
    CITRUS,
    RISOTTO,
    chicken_graph,
    citrus_graph,
    risotto_graph,
    seed,
)


def draft(**changes):
    return {
        "slug": f"recipe-{uuid4().hex}",
        "title": "Citrus Thyme Reduction",
        "base_servings": 4,
        "graph": citrus_graph().storage(),
        **changes,
    }


def find_node(graph, node_id):
    return next(node for node in graph["nodes"] if node["node_id"] == node_id)


async def publish(http, headers, payload=None):
    response = await http.post("/v1/dags", json=payload or draft(), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


async def test_cycle_uses_both_precedes_and_window(harness, make_key):
    _, http, _ = harness
    _, auth = await make_key("Creator")
    payload = draft()
    payload["graph"]["edges"].append(
        {
            "type": "WINDOW",
            "from_node_id": "serve",
            "to_node_id": "orange-juice",
            "min_delay_seconds": 0,
            "max_delay_seconds": 30,
        }
    )
    response = await http.post("/v1/dags", json=payload, headers=auth)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "CYCLE_DETECTED"
    assert (await http.get(f"/v1/dags/{payload['slug']}")).status_code == 404


@pytest.mark.parametrize(
    ("node_id", "field", "value", "error"),
    [
        ("orange-juice", "concept_uri", "kf:sku:sysco-orange-123", "FORBIDDEN_VENDOR_SKU"),
        ("orange-juice", "concept_uri", "kf:concept:usfoods-orange", "FORBIDDEN_VENDOR_SKU"),
        ("orange-juice", "concept_uri", "000012345678", "FORBIDDEN_VENDOR_SKU"),
        ("reduce", "hardware_capability", "Rational iCombi Pro", "FORBIDDEN_BRAND_HARDWARE"),
    ],
)
async def test_vendor_and_brand_rejected(harness, make_key, node_id, field, value, error):
    _, http, _ = harness
    _, auth = await make_key("Creator")
    payload = draft()
    find_node(payload["graph"], node_id)[field] = value
    response = await http.post("/v1/dags", json=payload, headers=auth)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == error


@pytest.mark.parametrize(
    ("extra", "code"),
    [
        ({"yield_factor": 1.16}, "UNEXPLAINED_MASS_GAIN"),
        ({"output_mass_g": 419}, "UNEXPLAINED_MASS_GAIN"),
        ({"yield_factor": 0.04}, "INVALID_YIELD_FACTOR"),
    ],
)
async def test_mass_balance_rejects_unexplained_gain(harness, make_key, extra, code):
    _, http, _ = harness
    _, auth = await make_key("Creator")
    payload = draft()
    find_node(payload["graph"], "reduce").update(extra)
    response = await http.post("/v1/dags", json=payload, headers=auth)
    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == code


async def test_lint_promotion_and_deterministic_si_scaling(harness, make_key):
    _, http, client = harness
    _, auth = await make_key("Creator")
    payload = draft()
    criteria = {"min_internal_temp_c": 87.5, "hold_seconds": 30}
    graph = payload["graph"]
    find_node(graph, "reduce").update(
        exit_criteria=criteria,
        duration_seconds=240,
        target_temp_c=95,
        output_mass_g=182,
    )
    find_node(graph, "lemon-juice")["scaling_exponent"] = 0
    for uri in ("kf:concept:orange-juice", "kf:concept:lemon-juice", "kf:concept:thyme"):
        client.concepts[uri].nutrition_per_100g.iron_mg = 2
        client.concepts[uri].nutrition_per_100g.protein_g = 1
    created = await publish(http, auth, payload)
    rev = created["revision"]
    assert rev["trust_tier"] == 1
    assert rev["lint_report"]["all_concepts_resolved"] is True
    assert rev["nutrition_per_serving"] == pytest.approx(
        {
            "calories": (3 * 45 + 0.6 * 22 + 0.04 * 101) / 4,
            "protein_g": 0.91,
            "iron_mg": 1.82,
        }
    )

    response = await http.get(f"/v1/dags/{created['slug']}?semver=1.0.0&servings=500")
    assert response.status_code == 200, response.text
    scaled = response.json()["revision"]
    assert scaled["servings"] == 500
    assert scaled["content_hash_sha256"] == rev["content_hash_sha256"]
    assert find_node(scaled["graph"], "orange-juice")["quantity"] == 37_500
    assert find_node(scaled["graph"], "lemon-juice")["quantity"] == 60
    assert find_node(scaled["graph"], "serve")["servings"] == 500
    reducer = find_node(scaled["graph"], "reduce")
    assert reducer["output_mass_g"] == 22_750
    assert reducer["exit_criteria"] == criteria
    assert reducer["duration_seconds"] == 240
    assert reducer["target_temp_c"] == 95
    original = await http.get(f"/v1/dags/{created['id']}")
    assert find_node(original.json()["revision"]["graph"], "orange-juice")["quantity"] == 300


async def test_fork_pr_merge_and_ratings(harness, make_key):
    _, http, _ = harness
    _, owner = await make_key("Maintainer")
    _, contributor = await make_key("Contributor")
    parent = await publish(http, owner)
    parent_id = parent["id"]
    path = f"/v1/dags/{parent_id}"
    fork = await http.post(
        f"{path}/forks",
        json={"slug": f"fork-{uuid4().hex}"},
        headers=contributor,
    )
    assert fork.status_code == 201, fork.text
    fork_data = fork.json()
    assert fork_data["parent_dag_id"] == parent_id
    assert fork_data["fork_base_revision_id"] == parent["revision"]["id"]

    candidate = deepcopy(fork_data["revision"]["graph"])
    find_node(candidate, "thyme")["quantity"] = 8
    denied = await http.post(
        f"{path}/revisions",
        headers=contributor,
        json={
            "semver": "1.1.0",
            "base_servings": 4,
            "graph": candidate,
        },
    )
    assert denied.status_code == 403
    edited = await http.post(
        f"/v1/dags/{fork_data['id']}/revisions",
        headers=contributor,
        json={
            "semver": "1.1.0",
            "base_servings": 4,
            "graph": candidate,
        },
    )
    assert edited.status_code == 201, edited.text

    proposal = await http.post(
        f"{path}/pull-requests",
        headers=contributor,
        json={
            "source_revision_id": edited.json()["id"],
            "title": "Adjust thyme",
            "rationale": "Strengthen the thyme flavor.",
        },
    )
    assert proposal.status_code == 201, proposal.text
    pr = proposal.json()
    assert pr["diff_summary"]["nodes"]["changed"] == ["thyme"]
    listing = await http.get(f"{path}/pull-requests")
    assert pr["id"] in [entry["id"] for entry in listing.json()["items"]]

    merge_url = f"/v1/pull-requests/{pr['id']}/merge"
    denied = await http.post(merge_url, headers=contributor)
    assert denied.status_code == 403
    assert denied.headers["X-Credits-Used"] == "2"
    merged = await http.post(merge_url, headers=owner)
    assert merged.status_code == 200, merged.text
    assert merged.headers["X-Credits-Used"] == "0"
    result = merged.json()
    assert result["status"] == "MERGED"
    assert result["diff_summary"] == pr["diff_summary"]
    revision = result["revision"]
    assert revision["semver"] == "1.0.1"
    assert len(revision["content_hash_sha256"]) == 64
    assert revision["content_hash_sha256"] not in {
        parent["revision"]["content_hash_sha256"],
        edited.json()["content_hash_sha256"],
    }
    assert find_node(revision["graph"], "thyme")["quantity"] == 8
    replay = await http.post(merge_url, headers=owner)
    assert replay.json()["revision"]["id"] == revision["id"]
    original = await http.get(f"{path}?semver=1.0.0")
    assert original.json()["revision"]["id"] == parent["revision"]["id"]
    current = await http.get(path)
    assert current.json()["current_revision_id"] == revision["id"]

    rating_path = f"/v1/revisions/{revision['id']}/ratings"
    assert (await http.post(rating_path, json={"rating": 5})).status_code == 401
    assert (await http.post(rating_path, headers=owner, json={"rating": 6})).status_code == 422
    for key, value in [(owner, 4), (contributor, 2), (contributor, 5)]:
        rating = await http.post(rating_path, headers=key, json={"rating": value})
        assert rating.status_code == 200
    assert rating.json()["avg_rating"] == 4.5
    assert rating.json()["rating_count"] == 2


async def test_tier_three_ed25519_and_tamper_detection(harness, make_key):
    app, http, _ = harness
    _, author = await make_key("Creator")
    private_key = Ed25519PrivateKey.generate()
    pem = (
        private_key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )
    signer_id, signer = await make_key("Culinary reviewer", role="CULINARY_REVIEWER", pem=pem)
    revision = (await publish(http, author))["revision"]
    revision_id = UUID(revision["id"])
    root = f"/v1/revisions/{revision_id}"
    scope = {
        "controls": ["thermal"],
        "jurisdiction": "CO",
        "notes": "Vérifié",
        "sample": {"variance": -0.0, "population": 1e20},
    }
    signature = private_key.sign(signature_payload(revision["content_hash_sha256"], scope))
    payload = {
        "scope_jsonb": scope,
        "signature_b64": base64.b64encode(signature).decode(),
        "signer_id": str(signer_id),
        "signer_role": "CULINARY_REVIEWER",
        "public_key_pem": pem,
    }
    response = await http.post(f"{root}/attest", headers=author, json=payload)
    assert response.status_code == 403
    invalid = await http.post(
        f"{root}/attest",
        headers=signer,
        json={**payload, "scope_jsonb": {"changed": True}},
    )
    assert invalid.status_code == 422
    assert invalid.json()["detail"]["code"] == "INVALID_ATTESTATION_SIGNATURE"
    accepted = await http.post(f"{root}/attest", headers=signer, json=payload)
    assert accepted.status_code == 201, accepted.text
    assert accepted.json()["trust_tier"] == 3
    verified = (await http.get(f"{root}/verify")).json()
    assert verified["valid"] is True
    assert verified["effective_trust_tier"] == 3
    assert verified["valid_attestations"] == 1

    async with app.state.sessions.begin() as db:
        await db.execute(
            update(TrustAttestation)
            .where(TrustAttestation.revision_id == revision_id)
            .values(scope_jsonb={"changed": True})
        )
    tampered_signature = (await http.get(f"{root}/verify")).json()
    assert tampered_signature["valid"] is False
    assert tampered_signature["content_hash_valid"] is True
    assert tampered_signature["effective_trust_tier"] == 1

    async with app.state.sessions.begin() as db:
        await db.execute(
            update(DagRevision).where(DagRevision.id == revision_id).values(base_servings=8)
        )
    tampered_content = (await http.get(f"{root}/verify")).json()
    assert tampered_content["valid"] is False
    assert tampered_content["content_hash_valid"] is False
    assert tampered_content["effective_trust_tier"] == 0


async def test_pinned_subrecipes_and_recursive_cycle(harness, make_key):
    app, http, _ = harness
    _, owner = await make_key("Maintainer")
    citrus = await publish(http, owner)
    async with app.state.sessions() as db:
        citrus_revision = await db.get(DagRevision, UUID(citrus["revision"]["id"]))
        graph = chicken_graph(citrus_revision).storage()
    find_node(graph, "citrus-reduction")["recipe_uri"] = citrus["canonical_uri"]
    chicken = await publish(http, owner, draft(graph=graph))
    assert chicken["revision"]["allergens"]["tree_nuts"] == "CONTAINS"
    assert chicken["revision"]["allergens"]["gluten"] == "CONTAINS"
    expanded = await http.get(f"/v1/dags/{chicken['slug']}?servings=8&expand_subrecipes=true")
    assert expanded.status_code == 200, expanded.text
    subrecipe = find_node(expanded.json()["revision"]["graph"], "citrus-reduction")
    assert subrecipe["servings"] == 4
    assert find_node(subrecipe["expanded_graph"], "orange-juice")["quantity"] == 300

    new_citrus = draft()["graph"]
    new_citrus["nodes"].append(
        {
            "type": "SUB_RECIPE",
            "node_id": "back-to-chicken",
            "recipe_uri": chicken["canonical_uri"],
            "recipe_version": "1.0.0",
            "recipe_content_hash_sha256": chicken["revision"]["content_hash_sha256"],
            "servings": 1,
        }
    )
    response = await http.post(
        f"/v1/dags/{citrus['id']}/revisions",
        headers=owner,
        json={
            "semver": "1.0.1",
            "base_servings": 4,
            "graph": new_citrus,
        },
    )
    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == "SUBRECIPE_CYCLE"


async def test_telemetry_and_unresolved_draft(harness, make_key):
    app, http, _ = harness
    _, auth = await make_key("Creator")
    good = (await publish(http, auth))["revision"]
    payload = draft(graph=risotto_graph().storage())
    find_node(payload["graph"], "cream")["concept_uri"] = "kf:concept:missing"
    draft_result = (await publish(http, auth, payload))["revision"]
    assert draft_result["trust_tier"] == 0
    assert draft_result["lint_report"]["all_concepts_resolved"] is False
    assert draft_result["nutrition_per_serving"] == {}

    run_graph_id = uuid4()
    async with app.state.sessions.begin() as db:
        service = TrustService(db)
        for _ in range(2):
            proved = await service.promote_to_telemetry_proven(
                UUID(good["id"]), run_graph_id, "1" * 64
            )
            assert proved.trust_tier == 2
    response = await http.get(f"/v1/revisions/{good['id']}/verify")
    assert response.json()["effective_trust_tier"] == 2
    assert response.json()["valid"] is True


async def test_commons_filters_and_quota_are_independent(harness, make_key):
    app, http, client = harness
    key_id, auth = await make_key("Commercial", tier=ApiTier.COMMERCIAL_METERED, quota=3)
    for item in ("orange-juice", "lemon-juice", "thyme"):
        client.concepts[f"kf:concept:{item}"].intrinsic_allergens.gluten = AllergenState.free_from
    recipe = await http.post("/v1/dags", json=draft(), headers=auth)
    assert recipe.status_code == 201, recipe.text
    assert recipe.headers["X-RateLimit-Remaining"] == "1"
    listing = await http.get(
        "/v1/dags",
        params={"q": "thyme", "min_trust_tier": 1, "free_from_allergens": "gluten"},
        headers=auth,
    )
    assert listing.status_code == 200
    assert listing.headers["X-RateLimit-Remaining"] == "0"
    assert recipe.json()["id"] in {item["id"] for item in listing.json()["items"]}
    blocked = await http.get("/v1/dags", headers=auth)
    assert blocked.status_code == 429
    assert blocked.headers["X-RateLimit-Remaining"] == "0"
    assert (await http.get("/v1/dags", headers={"X-API-Key": "invalid"})).status_code == 401

    anonymous = [await http.get("/v1/dags?limit=1") for _ in range(9)]
    assert [r.status_code for r in anonymous] == [200] * 8 + [429]
    assert anonymous[0].headers["X-RateLimit-Remaining"] == "7"
    assert anonymous[-1].headers["X-RateLimit-Remaining"] == "0"
    async with app.state.sessions.begin() as db:
        await db.execute(
            update(ApiKey).where(ApiKey.id == key_id).values(usage_month="2000-01")
        )
    reset = await http.get("/v1/dags", headers=auth)
    assert reset.status_code == 200
    assert reset.headers["X-RateLimit-Remaining"] == "2"


def test_seed_contract_compatible_graphs():
    for graph in (citrus_graph(), risotto_graph()):
        assert Graph.model_validate(graph.storage()).storage() == graph.storage()


async def test_concurrent_metering_admits_exactly_the_quota(harness, make_key):
    _, http, _ = harness
    _, auth = await make_key("Concurrent client", quota=3)
    responses = await asyncio.gather(
        *(http.get("/v1/dags?limit=1", headers=auth) for _ in range(8))
    )
    assert [r.status_code for r in responses].count(200) == 3
    assert [r.status_code for r in responses].count(429) == 5
    assert sorted(
        r.headers["X-RateLimit-Remaining"] for r in responses if r.status_code == 200
    ) == [
        "0",
        "1",
        "2",
    ]


async def test_seed_installs_pinned_recipes_and_is_repeatable(harness, make_key, test_db, capsys):
    _, http, _ = harness
    _, auth = await make_key("Seed maintainer")
    settings = Settings(database_url=test_db)
    for _ in range(2):
        await seed(settings, demo=True, existing_token=auth["X-API-Key"])
    assert f"lk:dag:{CITRUS}@1.0.0" in capsys.readouterr().out
    recipes = {}
    for slug in (CITRUS, CHICKEN, RISOTTO):
        response = await http.get(f"/v1/dags/{slug}?semver=1.0.0")
        assert response.status_code == 200, response.text
        recipes[slug] = response.json()["revision"]
    chicken = recipes[CHICKEN]["graph"]
    citrus = find_node(chicken, "citrus-reduction")
    assert citrus["recipe_content_hash_sha256"] == recipes[CITRUS]["content_hash_sha256"]
    assert find_node(chicken, "serve")["hardware_capability"] == "MICROWAVE"
    assert {
        (edge["from_node_id"], edge["to_node_id"])
        for edge in chicken["edges"]
        if edge["type"] == "SUBSTITUTE"
    } == {
        ("low-sodium-chicken-stock", "chicken-stock"),
        ("pepitas", "almonds"),
    }
    risotto = recipes[RISOTTO]["graph"]
    assert find_node(risotto, "vegetable-broth")["required_certifications"] == ["gluten-free"]
    assert any(
        edge["from_node_id"] == "oat-cream" and edge["type"] == "SUBSTITUTE"
        for edge in risotto["edges"]
    )


async def test_hydration_edge_explains_gain(harness, make_key):
    _, http, _ = harness
    _, auth = await make_key("Maintainer")
    payload = draft()
    graph = payload["graph"]
    find_node(graph, "reduce")["yield_factor"] = 1.2
    graph["nodes"].append(
        {
            "type": "INGREDIENT",
            "node_id": "water",
            "concept_uri": "kf:concept:water",
            "quantity": 100,
            "si_unit": "g",
        }
    )
    graph["edges"].append({"type": "PRECEDES", "from_node_id": "water", "to_node_id": "reduce"})
    await publish(http, auth, payload)
    payload["slug"] = f"recipe-{uuid4().hex}"
    find_node(graph, "water")["concept_uri"] = "kf:concept:rice-water-crackers"
    response = await http.post("/v1/dags", json=payload, headers=auth)
    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == "UNEXPLAINED_MASS_GAIN"


async def test_subrecipe_depth_limit(harness, make_key):
    _, http, _ = harness
    _, auth = await make_key("Maintainer")
    child = await publish(http, auth)

    def nested(recipe):
        return draft(
            graph={
                "nodes": [
                    {
                        "type": "SUB_RECIPE",
                        "node_id": "nested",
                        "recipe_uri": recipe["canonical_uri"],
                        "recipe_version": recipe["revision"]["semver"],
                        "servings": 4,
                        "recipe_content_hash_sha256": recipe["revision"]["content_hash_sha256"],
                    }
                ],
                "edges": [],
            }
        )

    for _ in range(5):
        child = await publish(http, auth, nested(child))
    response = await http.post("/v1/dags", json=nested(child), headers=auth)
    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == "SUBRECIPE_DEPTH_EXCEEDED"


async def test_reject_stale_proposal_and_resubmit_against_new_head(harness, make_key):
    _, http, _ = harness
    _, owner = await make_key("Maintainer")
    _, author = await make_key("Contributor")
    dag = await publish(http, owner)
    root = f"/v1/dags/{dag['id']}"
    fork = await http.post(f"{root}/forks", json={"slug": f"fork-{uuid4().hex}"}, headers=author)
    assert fork.status_code == 201, fork.text
    graph = fork.json()["revision"]["graph"]
    find_node(graph, "thyme")["quantity"] = 8
    edited = await http.post(
        f"/v1/dags/{fork.json()['id']}/revisions",
        headers=author,
        json={"semver": "1.1.0", "base_servings": 4, "graph": graph},
    )
    assert edited.status_code == 201, edited.text
    proposal = {"source_revision_id": edited.json()["id"], "title": "Thyme", "rationale": "Flavor"}
    opened = await http.post(f"{root}/pull-requests", headers=author, json=proposal)
    assert opened.status_code == 201, opened.text
    pull = f"/v1/pull-requests/{opened.json()['id']}"
    current = dag["revision"]["graph"]
    find_node(current, "orange-juice")["quantity"] = 400
    revised = await http.post(
        f"{root}/revisions",
        headers=owner,
        json={"semver": "1.0.1", "base_servings": 4, "graph": current},
    )
    assert revised.status_code == 201, revised.text
    stale = await http.post(f"{pull}/merge", headers=owner)
    assert stale.status_code == 409 and stale.json()["detail"]["code"] == "STALE_PULL_REQUEST"
    rejected = await http.post(f"{pull}/reject", headers=owner)
    assert rejected.json()["status"] == "REJECTED"
    reopened = await http.post(f"{root}/pull-requests", headers=author, json=proposal)
    assert reopened.status_code == 201, reopened.text
    merged = await http.post(f"/v1/pull-requests/{reopened.json()['id']}/merge", headers=owner)
    assert merged.status_code == 200, merged.text
    graph = merged.json()["revision"]["graph"]
    assert find_node(graph, "thyme")["quantity"] == 8
    assert find_node(graph, "orange-juice")["quantity"] == 400
