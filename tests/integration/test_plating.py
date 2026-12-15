from pathlib import Path

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from packages.core.models import ApiUsageEvent
from packages.core.models.plating import PLATING_TABLES
from services.api.main import create_app
from services.gateway.main import app as gateway
from tests.unit.test_gastrophysics import clinical, observation


def test_gateway_mcp_and_metered_release(db_engine, monkeypatch):
    api = TestClient(create_app(db_engine))
    first, second = [{"X-API-Key": api.post("/v1/keys").json()["api_key"]} for _ in range(2)]

    async def relay(owner, method, path, **kwargs):
        return api.request(
            method,
            path,
            headers=kwargs.get("headers"),
            params=kwargs.get("params"),
            json=kwargs.get("payload"),
        )

    monkeypatch.setattr("services.gateway.plating_tools.call", relay)
    client = TestClient(gateway)

    def rpc(name, data):
        response = client.post(
            "/mcp",
            headers=first,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": name, "arguments": data},
            },
        )
        return response.json()["result"]

    p = clinical()
    assert api.post("/v1/plating/specify", json=p.model_dump(mode="json")).status_code == 401
    spec = api.post("/v1/plating/specify", json=p.model_dump(mode="json"), headers=first)
    assert spec.status_code == 200 and spec.headers["X-Data-License"] == "PUBLIC_FACTUAL_CLEAN"
    assert not rpc("specify_plating_dag", p.model_dump(mode="json"))["isError"]
    candidate = dict(mode="home", components=[c.model_dump(mode="json") for c in p.components])
    assert not rpc("audit_plate_pairing", candidate)["isError"]
    assert not rpc(
        "compose_plate_pairing", dict(mode="home", primary_anchor=candidate["components"][0])
    )["isError"]
    thermal = rpc("simulate_plating_physics", dict(kind="thermal", shape="fanned", compare=True))
    assert not thermal["isError"] and "191.5" in thermal["content"][0]["text"]
    identifier = spec.json()["spec_request_id"]
    payload = observation(p).model_dump(mode="json") | {"spec_request_id": identifier}
    assert api.post("/v1/plating/audit", headers=second, json=payload).status_code == 404
    assert (
        api.post("/v1/plating/audit", headers=first, json=payload).json()["status"]
        == "PASS_CLINICAL_READY"
    )
    payload["bedside"]["c1"]["rigid_gel"] = True
    result = rpc("audit_plated_dish", payload)
    assert not result["isError"] and "CLINICAL_HARD_BLOCK" in result["content"][0]["text"]
    assert not rpc("lookup_debunked_myths", {"domain": "clinical_tableware"})["isError"]
    assert rpc("lookup_debunked_myths", {"extra": "bad"})["isError"]
    assert api.get("/v1/knowledge/references/REF-P18", headers=first).json()["applied_in"]
    assert api.get("/v1/knowledge/myths/no-such-myth", headers=first).status_code == 404
    with db_engine.connect() as connection:
        rows = connection.execute(
            sa.select(ApiUsageEvent.route, ApiUsageEvent.units).where(
                ApiUsageEvent.route.like("%/v1/plating/%")
            )
        ).all()
        assert ("POST /v1/plating/specify", 3) in rows and ("POST /v1/plating/audit", 5) in rows


def test_canonical_rights_and_foreign_keys(db):
    core = sa.inspect(db.connection())
    for name, table in PLATING_TABLES.items():
        assert name not in core.get_table_names(schema="odbl_isolated")
        assert all(
            fk["referred_schema"] == "canonical_core"
            for fk in core.get_foreign_keys(name, schema="canonical_core")
        )
        if name != "plating_requests":
            assert db.scalar(sa.select(sa.func.count()).select_from(table)) > 0
    assert (
        db.scalar(
            sa.text(
                "SELECT count(*) FROM canonical_core.evidence_references WHERE license_tier != 'PUBLIC_FACTUAL_CLEAN'"
            )
        )
        == 0
    )
    checksum = db.scalar(
        sa.text(
            "SELECT checksum FROM canonical_core.evidence_artifacts WHERE source_system='knowingfood_stack2'"
        )
    )
    import hashlib

    edition = Path(__file__).resolve().parents[2] / "packages/core/gastrophysics/catalog-v1.json"
    assert checksum == hashlib.sha256(edition.read_bytes()).hexdigest()
    with pytest.raises(sa.exc.IntegrityError), db.begin_nested():
        db.execute(
            sa.text(
                "UPDATE canonical_core.evidence_references SET license_tier='ODBL_SHARE_ALIKE_ISOLATED' WHERE ref_id='REF-P29'"
            )
        )
