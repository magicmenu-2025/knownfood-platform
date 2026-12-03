import asyncio
import json
import os
import socket
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import aiomqtt
import httpx
import pytest
import uvicorn
import websockets
from alembic.config import Config
from fhirclient.models.observation import Observation
from pydantic import SecretStr
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import command
from app.db.models import DagRevision, ReservationRequest, RunGraph, TelemetryProof
from app.services.haccp_evaluator import digest
from app.services.metering_tiers import ApiTier
from app.services.sourcing_resolver import build_consolidated_prep_window_batch
from openfood_schemas.validation import validate_payload
from scripts.seed_m2 import seed
from scripts.seed_m3_diets import seed_diets
from scripts.seed_m4_ops import LOT, demo_registry, sample_orders, topology
from services.edge_bridge.adapters import normalize
from services.edge_bridge.bridge import Spool, listen
from services.edge_bridge.simulator import thermal_ramp


def test_partition_roundtrip(migration_db):
    cfg = Config("alembic.ini")
    cfg.attributes["database_url"] = migration_db

    async def partitions(up):
        engine = create_async_engine(migration_db)
        try:
            async with engine.begin() as conn:
                assert (
                    await conn.scalar(
                        text("SELECT current_setting('server_version_num')::int / 10000")
                    )
                    == 16
                )
                if not up:
                    assert await conn.scalar(text("SELECT to_regclass('telemetry_events')")) is None
                    return
                assert (
                    await conn.scalar(
                        text("SELECT pg_get_partkeydef('telemetry_events'::regclass)")
                    )
                ) == "RANGE (ts)"
                count = text(
                    "SELECT count(*) FROM pg_inherits WHERE inhparent='telemetry_events'::regclass"
                )
                assert await conn.scalar(count) == 4
                for _ in range(2):
                    await conn.execute(
                        text(
                            "SELECT ensure_telemetry_month((current_date+interval '2 years')::date)"
                        )
                    )
                assert await conn.scalar(count) == 5
        finally:
            await engine.dispose()

    command.upgrade(cfg, "head")
    asyncio.run(partitions(True))
    command.downgrade(cfg, "0002")
    asyncio.run(partitions(False))
    command.upgrade(cfg, "head")
    asyncio.run(partitions(True))
    command.check(cfg)


async def post(http, path, auth, data, expected=None):
    response = await http.post("/v1/" + path, json=data, headers=auth)
    if expected:
        assert response.status_code == expected, response.text
    else:
        assert response.is_success, response.text
    return response.json()


@pytest.fixture
async def kitchen(harness, make_key):
    app, http, _ = harness
    owner, auth = await make_key("Operations", tier=ApiTier.MISSION_GRANT)
    client = app.state.knownfood = demo_registry()
    key = "m4-test-only-" + uuid4().hex
    app.state.settings.scoped_token_secret = SecretStr(key)
    await seed(app.state.settings, True, auth["X-API-Key"])
    due = (datetime.now(ZoneInfo("America/Denver")) + timedelta(days=1)).replace(hour=18, minute=0)
    async with app.state.sessions.begin() as db:
        await seed_diets(db)
        orders = await sample_orders(db, owner, key.encode(), due)
    template = topology(client).model_dump(mode="json")
    twin = await post(http, "twins", auth, template)
    validate_payload("librekitchen/ops", twin["ops_v1"])
    return app, http, owner, auth, twin, template, [o.model_dump(mode="json") for o in orders]


async def test_three_orders_receipts_thermal_proofs_and_intake(kitchen, make_key):
    app, http, _, auth, twin, _, orders = kitchen
    compiled = await post(http, "runs/compile", auth, {"twin_id": twin["id"], "orders": orders})
    run_id = UUID(compiled["id"])
    route = f"runs/{run_id}"
    _, outsider = await make_key("Other kitchen")
    assert (await http.get("/v1/" + route, headers=outsider)).status_code == 404
    for wire in compiled["ops_v1"]:
        validate_payload("librekitchen/ops", wire)
    nodes = compiled["merged_graph"]["nodes"]
    roasts = [n for n in nodes if n.get("step", {}).get("node_id") == "roast"]
    assert len(roasts) == 1 and roasts[0]["type"] == "SharedBatchNode"
    assert roasts[0]["order_ids"] == ["A", "B"] and roasts[0]["mass_g"] == 350
    assert roasts[0]["station_id"] == "station-b-combi-oven"
    edges = compiled["merged_graph"]["edges"]
    (roast_fork,) = [e["to_node_id"] for e in edges if e["from_node_id"] == roasts[0]["id"]]
    assert next(n for n in nodes if n["id"] == roast_fork)["type"] == "LateStageForkNode"
    branches = [e for e in edges if e["from_node_id"] == roast_fork]
    assert len(branches) == 2
    assert sum(e["mass_g"] for e in branches) == pytest.approx(350 * 0.8)
    assert all(n["zone_id"] == "zone-a" for n in nodes if "C" in n["order_ids"])
    plan = compiled["sourcing_plan"]
    assert plan["unresolved_gaps"] == []
    (offer,) = [a for a in plan["allocations"] if a["source"] == "OFFER"]
    assert offer["channel_type"] == "RETAIL_SINGLE_UNIT" and offer["lead_time_minutes"] == 60
    assert offer["seller_id"] != offer["fulfillment_carrier_id"]
    card = (
        await http.get(
            "/v1/reservations/" + compiled["reservations"][0]["id"] + "/prep-card", headers=auth
        )
    ).json()
    assert (
        card["allergen_zone"] == "zone-a"
        and card["incoming"][0]["qr_payload"]["traceability_lot_code"] == LOT
    )
    assert (
        card["adapted_steps"] and card["swaps"] and card["required_free_from"] == ["gluten", "milk"]
    )
    assert card["guest_sourcing_surcharge_cents"] == 0 and card["restaurant_fee_cents"] == 1200
    assert (
        await http.get("/v1/" + route + "/fhir-intake?order_id=B", headers=auth)
    ).status_code == 409
    # Replay buffered device observations from inside the run window.
    start = datetime.now(UTC) - timedelta(minutes=2)
    async with app.state.sessions.begin() as db:
        run = await db.get(RunGraph, run_id)
        run.started_at = start - timedelta(seconds=1)
    source = {
        "location_id": "denver-specialty",
        "name": "South Denver Specialty",
        "uri": "urn:demo:denver-specialty",
    }
    receipt = {
        "event_id": str(uuid4()),
        "allocation_id": offer["allocation_id"],
        "observed_at": start.isoformat(),
        "traceability_lot_code": LOT,
        "tlc_source": source,
        "previous_source": source,
        "quantity_si": offer["ordered_quantity_si"],
        "custody_temp_c": 6,
    }
    hot = await post(http, route + "/receive", auth, receipt)
    assert not hot["passed"]
    receipt.update(event_id=str(uuid4()), custody_temp_c=3.4)
    cold = await post(http, route + "/receive", auth, receipt)
    assert cold["passed"] and await post(http, route + "/receive", auth, receipt) == cold
    assert len(app.state.knownfood.trace_events) == 2
    critical = [
        n for n in nodes if "min_internal_temp_c" in n.get("step", {}).get("exit_criteria", {})
    ]
    assert len(critical) == 3
    # Both microwave gateways reconnect first. Their later observations need the oven proof.
    for n in reversed(critical):
        thermal_start = start if n["step"]["node_id"] == "roast" else start + timedelta(seconds=40)
        for _, raw in thermal_ramp(run_id, n["id"], n["station_id"], thermal_start):
            body = normalize(UUID(twin["id"]), raw).model_dump(mode="json")
            result = await post(http, "telemetry/ingest", auth, body)
        assert (await post(http, "telemetry/ingest", auth, body))["replayed"]
    assert result["status"] == "COMPLETED"
    audit = (await http.get("/v1/" + route + "/compliance", headers=auth)).json()["assertions"]
    proofs = set()
    for row in audit:
        wire = {
            k: v for k, v in row.items() if k not in {"assertion_type", "passed", "evidence_window"}
        }
        validate_payload("librekitchen/ops", wire)
        assert row["proof_hash_sha256"] == digest(
            {
                "run_graph_id": str(run_id),
                "run_node_id": row["node_id"],
                "assertion_type": row["assertion_type"],
                "passed": row["passed"],
                "evidence": row["evidence_window"],
            }
        )
        if row["assertion_type"] == "HACCP_COOK_TEMP" and row["passed"]:
            assert all(s["measurement"] == "core" for s in row["evidence_window"]["samples"])
            assert len(row["telemetry_event_ids"]) >= 4
            proofs.add(row["proof_hash_sha256"])
    assert len(proofs) == 3
    intake = (await http.get("/v1/" + route + "/fhir-intake?order_id=B", headers=auth)).json()
    assert Observation(intake).as_json() == intake
    assert intake["identifier"][0]["value"] == "B"
    references = {e["valueString"] for e in intake["extension"]}
    assert references < proofs and len(references) == 2
    b = next(o for o in compiled["orders"] if o["order_id"] == "B")
    assert {
        c["code"]["coding"][0]["code"]: c["valueQuantity"]["value"] for c in intake["component"]
    } == b["nutrients"]
    async with app.state.sessions() as db:
        for rid in {UUID(o["dag_revision_id"]) for o in orders}:
            assert (await db.get(DagRevision, rid)).trust_tier == 2
            assert (await db.get(TelemetryProof, rid)).run_graph_id == run_id


async def test_isolation_capacity_and_token_rejection(kitchen):
    _, http, _, auth, twin, template, orders = kitchen
    template["zones"][1]["certified_free_from"] = ["milk"]
    unsafe = await post(http, "twins", auth, template)
    error = await post(http, "runs/compile", auth, {"twin_id": unsafe["id"], "orders": orders}, 409)
    assert error["detail"]["code"] == "NO_SAFE_ALLERGEN_ZONE"
    template["equipment"][0]["max_batch_mass_g"] = 100
    small = await post(http, "twins", auth, template)
    compiled = await post(
        http, "runs/compile", auth, {"twin_id": small["id"], "orders": orders[:2]}
    )
    roasts = [
        n for n in compiled["merged_graph"]["nodes"] if n.get("step", {}).get("node_id") == "roast"
    ]
    assert len(roasts) == 4 and sum(n["mass_g"] for n in roasts) == 350
    assert all(n["mass_g"] <= 100 for n in roasts)
    await post(
        http,
        "runs/compile",
        auth,
        {"twin_id": twin["id"], "orders": [{**orders[0], "token": "invalid"}]},
        401,
    )


async def test_courier_cutoff_amortization_and_handoff(kitchen):
    app, http, owner, auth, twin, template, orders = kitchen
    second = await post(http, "twins", auth, {**template, "name": "Second stop"})
    order = orders[-1]
    stops = []
    for t, model, fees in (
        (twin, "HYBRID_SPLIT", (700, 500)),
        (second, "PREPAID_EXPERIENCE", (1400, 0)),
    ):
        handoff = await post(
            http,
            "reservations/persona-handoff",
            auth,
            {
                **order,
                "twin_id": t["id"],
                "reservation": {**order["reservation"], "pricing_model": model},
            },
        )
        card = (
            await http.get("/v1/reservations/" + handoff["id"] + "/prep-card", headers=auth)
        ).json()
        assert (card["guest_sourcing_surcharge_cents"], card["restaurant_fee_cents"]) == fees
        stops.append(UUID(t["id"]))
    due = datetime.fromisoformat(order["reservation"]["due_at"]).astimezone(
        ZoneInfo("America/Denver")
    )
    preview = await post(
        http,
        "sourcing/consolidate-prep-window",
        auth,
        {"twin_ids": list(map(str, stops)), "service_date": due.date().isoformat()},
    )
    assert len(preview["routes"]) == 1
    cutoff = due.replace(hour=13, minute=30, second=0, microsecond=0)
    async with app.state.sessions.begin() as db:
        (route,) = await build_consolidated_prep_window_batch(db, stops, owner, cutoff)
        assert route["finalized"] and datetime.fromisoformat(route["dispatch_at"]).hour == 14
        assert len(route["stops"]) == 2 and [s["delivery_fee_cents"] for s in route["stops"]] == [
            600,
            600,
        ]
        assert await build_consolidated_prep_window_batch(db, stops, owner, cutoff) == [route]
        third = await db.scalar(
            select(ReservationRequest).where(ReservationRequest.twin_id == stops[0])
        )
        third.status = "PLANNED"
        third.created_at = cutoff + timedelta(seconds=1)
        await db.flush()
        assert (
            await build_consolidated_prep_window_batch(
                db, [stops[0]], owner, cutoff + timedelta(minutes=1)
            )
            == []
        )


async def test_edge_spool_recovers_in_order_after_restart(tmp_path):
    path = tmp_path / "spool.sqlite"
    spool = Spool(path)
    sent = []
    unavailable = True

    def api(request):
        if unavailable:
            return httpx.Response(503)
        sent.append(request.content.decode())
        return httpx.Response(200)

    async with httpx.AsyncClient(
        base_url="http://api", transport=httpx.MockTransport(api)
    ) as client:
        spool.append('{"seq":1}')
        assert await spool.flush(client) == 0
        spool.close()
        spool = Spool(path)
        spool.append('{"seq":2}')
        unavailable = False
        assert await spool.flush(client) == 2 and await spool.flush(client) == 0
    spool.close()
    assert sent == ['{"seq":1}', '{"seq":2}']


def test_gateway_units_and_probe_identity():
    start = datetime.now(UTC)
    run, twin = uuid4(), uuid4()
    _, raw = next(thermal_ramp(run, "roast", "oven", start))
    assert normalize(twin, raw).measurement == "chamber"
    assert (
        normalize(twin, {**raw, "browse_name": "ActualInternalCoreTemperature_1"}).measurement
        == "core"
    )
    with pytest.raises(ValueError):
        normalize(twin, {**raw, "browse_name": "SetInternalCoreTemperature"})
    for equipment in ("BLAST_CHILLER", "HOLD_CABINET"):
        ndp = {
            **raw,
            "protocol": "NAFEM_NDP",
            "point": "cabinet_temperature",
            "equipment_type": equipment,
            "value": 41,
            "unit": "F",
        }
        assert normalize(twin, ndp).event.value == 5
    matter = {
        **raw,
        "protocol": "MATTER_1_3",
        "cluster": "TemperatureMeasurement",
        "attribute": "MeasuredValue",
        "value": 7460,
    }
    assert (
        normalize(twin, matter).event.value == 74.6
        and normalize(twin, matter).measurement == "chamber"
    )


async def test_moq_allergen_unknown_and_incompatible_order(kitchen):
    app, http, _, auth, twin, template, orders = kitchen
    # Both offers arrive in time; the wholesale MOQ alone disqualifies the cheaper case.
    client = app.state.knownfood
    client.offers[0].availability.lead_time_minutes = 20
    template["inventory"].append(
        {
            **template["inventory"][0],
            "concept_uri": "kf:concept:oat-cream",
            "lot_id": "unknown-contact",
            "certifications": ["gluten-free"],
            "certified_free_from": ["milk"],
        }
    )
    target = await post(http, "twins", auth, template)
    result = await post(
        http, "runs/compile", auth, {"twin_id": target["id"], "orders": [orders[-1]]}
    )
    (oat,) = [
        a
        for a in result["sourcing_plan"]["allocations"]
        if a["concept_uri"] == "kf:concept:oat-cream"
    ]
    assert oat["channel_type"] == "RETAIL_SINGLE_UNIT"
    client.concepts["kf:concept:oat-cream"].intrinsic_allergens.gluten = None
    failure = await post(
        http, "runs/compile", auth, {"twin_id": twin["id"], "orders": [orders[-1]]}, 422
    )
    assert failure["detail"]["code"] == "INCOMPATIBLE"


async def test_hold_rejects_gaps_and_mixed_sensors(kitchen):
    app, http, _, auth, twin, _, orders = kitchen
    run = await post(http, "runs/compile", auth, {"twin_id": twin["id"], "orders": orders[:1]})
    node = next(
        n for n in run["merged_graph"]["nodes"] if n.get("step", {}).get("node_id") == "roast"
    )
    start = datetime.now(UTC) - timedelta(minutes=2)
    async with app.state.sessions.begin() as db:
        (await db.get(RunGraph, UUID(run["id"]))).started_at = start
    for offset in (0, 5, 15, 20, 25):
        sample = {
            "protocol": "MQTT_PROBE",
            "observed_at": (start + timedelta(seconds=offset)).isoformat(),
            "run_graph_id": run["id"],
            "node_id": node["id"],
            "station_id": node["station_id"],
            "sensor_id": "second" if offset == 20 else "first",
            "core_temp_c": 75,
        }
        await post(
            http,
            "telemetry/ingest",
            auth,
            normalize(UUID(twin["id"]), sample).model_dump(mode="json"),
        )
    audit = (await http.get(f"/v1/runs/{run['id']}/compliance", headers=auth)).json()
    assert not any(r["passed"] for r in audit["assertions"])


@pytest.mark.skipif(
    "MQTT_TEST_PORT" not in os.environ, reason="set MQTT_TEST_PORT for the Compose broker"
)
async def test_live_broker_bridge_http_and_websocket(kitchen, tmp_path):
    app, http, _, auth, twin, _, orders = kitchen
    result = await post(http, "runs/compile", auth, {"twin_id": twin["id"], "orders": orders[:1]})
    run = UUID(result["id"])
    node = next(
        n for n in result["merged_graph"]["nodes"] if n.get("step", {}).get("node_id") == "roast"
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, lifespan="off", log_level="error"))
    broker_port = int(os.environ["MQTT_TEST_PORT"])
    spool = Spool(tmp_path / "mqtt.sqlite")
    identifier = "test-" + uuid4().hex
    serve = asyncio.create_task(server.serve(sockets=[sock]))
    bridge = asyncio.create_task(listen(spool, "127.0.0.1", broker_port, identifier))
    try:
        async with asyncio.timeout(15):
            while not server.started:  # noqa: ASYNC110 - uvicorn exposes a readiness flag.
                await asyncio.sleep(0.02)
            async with (
                websockets.connect(
                    f"ws://127.0.0.1:{port}/v1/telemetry/stream/{twin['id']}",
                    additional_headers=auth,
                ) as ws,
                httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}", headers=auth) as api,
                aiomqtt.Client("127.0.0.1", port=broker_port) as mqtt,
            ):
                _, raw = next(thermal_ramp(run, node["id"], node["station_id"], datetime.now(UTC)))
                while not await spool.flush(api):
                    await mqtt.publish(
                        f"librekitchen/{twin['id']}/telemetry", json.dumps(raw), qos=1
                    )
                    await asyncio.sleep(0.05)
                streamed = json.loads(await ws.recv())
                assert streamed["event"]["run_graph_id"] == "lk:run:" + str(run)
                validate_payload("librekitchen/ops", streamed["event"])
    finally:
        bridge.cancel()
        await asyncio.gather(bridge, return_exceptions=True)
        server.should_exit = True
        await serve
        sock.close()
        spool.close()
        async with aiomqtt.Client(
            "127.0.0.1", port=broker_port, identifier=identifier, clean_session=True
        ):
            pass


async def test_ops_seed_replay_on_fresh_database(migration_db, monkeypatch, capsys):
    from app.config import Settings
    from app.db.models import KitchenTwin
    from scripts.seed_m4_ops import seed_ops

    cfg = Config("alembic.ini")
    cfg.attributes["database_url"] = migration_db
    await asyncio.to_thread(command.upgrade, cfg, "head")
    settings = Settings(database_url=migration_db, scoped_token_secret=SecretStr(uuid4().hex))
    monkeypatch.delenv("LIBREKITCHEN_SEED_API_KEY", raising=False)
    await seed_ops(settings)
    await seed_ops(settings)
    capsys.readouterr()
    engine = create_async_engine(migration_db)
    try:
        async with engine.connect() as conn:
            assert len((await conn.execute(select(KitchenTwin.id))).all()) == 1
            (run,) = (await conn.execute(select(RunGraph.source_orders_jsonb))).scalars()
            assert [o["order_id"] for o in run] == ["A", "B", "C"]
            assert len((await conn.execute(select(ReservationRequest.id))).all()) == 1
    finally:
        await engine.dispose()
