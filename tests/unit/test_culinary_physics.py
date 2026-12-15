from asyncio import run

import pytest
from fastapi.testclient import TestClient

from services.gateway.authoring import SynthesisRequest, synthesize
from services.gateway.main import app
from services.gateway.validation import lint_plan
from services.physics.calculators import required_hold
from services.physics.cases import case_graph
from services.physics.gate import CulinaryPhysicsGate
from services.physics.models import KitchenContext

EXPECTED = {
    "chicken-pan-sauce": "W3 T1 T2 C1 T3 T4 R2 C3 C4",
    "braised-chuck": "T1 T2 C1 C2 C4 T4 R4",
    "mushroom-risotto": "R1 T1 T2 C1 T3 R3 C3 W2",
    "roasted-brussels-sprouts": "T1 T2 T3 C1 C2 C4 R2",
    "tomato-basil-soup": "C3 R1 C1 C4 R4",
}


@pytest.mark.parametrize("slug,rules", EXPECTED.items())
def test_monograph_cases(slug, rules):
    client = TestClient(app)

    def audit(flawed):
        fixture = client.get(f"/v1/physics/cases/{slug}", params={"flawed": flawed})
        assert fixture.status_code == 200
        response = client.post("/v1/physics/audit", json={"dag": fixture.json()})
        assert response.status_code == 200, response.text
        return response.json()

    flawed = audit(True)
    assert {v["rule_id"] for v in flawed["violations"]} == {"PHY-" + r for r in rules.split()}
    assert not flawed["passed"]
    corrected = audit(False)
    assert corrected["passed"], corrected
    assert not [v for v in corrected["violations"] if v["criticality"] != "minor"]
    assert corrected["trust_tier_eligible"].startswith("Tier 1P")
    assert set(corrected["node_states"]) == {n["node_id"] for n in corrected["dag"]["nodes"]}


def test_synthesis_uses_real_gate_offline(monkeypatch):
    monkeypatch.delenv("PHYSICS_MODEL_ID", raising=False)
    result = run(synthesize(SynthesisRequest(intent="mushroom-risotto"), {}))
    assert result["status"] == "VERIFIED"
    assert [r["passed"] for r in result["verification_trace"]] == [False, True]
    assert result["dag"]["dag_id"].startswith("kf:dag:")
    wire = result["dag_v1_1"]
    assert wire["recipe_uri"] == result["dag"]["dag_id"]
    assert wire["trust_tier"] == 1 and wire["physics_audit"]["passed"]
    assert all(n["physics_state"]["mass_g"] > 0 for n in wire["nodes"])


def test_uncertain_safety_blocks_eligibility():
    graph = case_graph("chicken-pan-sauce")
    sear = next(n for n in graph.nodes if n.node_id == "sear")
    sear.params.min_core_temp_f = 150
    sear.params.hold_seconds = 168
    report = CulinaryPhysicsGate().audit(
        graph, KitchenContext(), structural_lint=run(lint_plan(graph))
    )
    assert not report["passed"] and report["missing_evidence"]


def test_published_lower_bounds_and_zero_dwell():
    assert required_hold("chicken_5pct_fat", 150) == pytest.approx(168)
    assert required_hold("chicken_5pct_fat", 161.99) == 11.7
    assert required_hold("chicken_5pct_fat", 162) == 0
    assert required_hold("beef_pork", 129.99) is None
    assert required_hold("beef_pork", 130) == 6720


def test_openapi_and_mcp():
    client = TestClient(app)
    schema = client.get("/openapi.json").json()
    assert schema["openapi"].startswith("3.1")
    for path in ["/v1/search", "/v1/twins", "/v1/dags/synthesize", "/v1/physics/simulate"]:
        assert path in schema["paths"]
    rpc = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tools = rpc.json()["result"]["tools"]
    assert len(tools) == 15
    assert all(t["inputSchema"]["type"] == "object" for t in tools)


def test_bare_graph_and_signed_namespace():
    from services.gateway.namespace import translate

    graph = case_graph("tomato-basil-soup").model_dump(exclude_none=True, exclude_unset=True)
    response = TestClient(app).post("/v1/physics/audit", json=graph)
    assert response.status_code == 200 and response.json()["passed"]
    signed = {"diet_uri": "lk:diet:example", "attestations": [{"signature": "unchanged"}]}
    record = {"canonical_uri": "lk:diet:example@1.0.0", "diet_v1": signed}
    projected = translate(record, "kf")
    assert projected == {"canonical_uri": "kf:diet:example@1.0.0", "diet_v1": signed}
    assert translate({"dag_revision": "kf:dag:soup@1.0.0"}, "lk") == {
        "dag_revision": "lk:dag:soup@1.0.0"
    }
