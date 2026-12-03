import asyncio
import json
from types import SimpleNamespace
from uuid import uuid4

from app import aws_runtime
from app.aws_secrets import database_url
from services.edge_bridge.adapters import normalize
from services.edge_bridge.simulator import thermal_ramp


async def test_cloud_socket_checks_metered_owner_and_disconnects(harness, make_key, monkeypatch):
    from scripts.seed_m4_ops import demo_registry, topology

    app, _, _ = harness
    owner, auth = await make_key("kitchen")
    _, stranger = await make_key("other kitchen")
    twin_id = uuid4()
    async with app.state.sessions.begin() as db:
        db.add(topology(demo_registry()).record(owner, twin_id))
    stored = []
    client = SimpleNamespace(
        put_item=lambda **v: stored.append(v), delete_item=lambda **v: stored.append(v)
    )
    monkeypatch.setattr(aws_runtime, "aws_client", lambda _: client)
    monkeypatch.setattr(aws_runtime, "settings", lambda: app.state.settings)
    monkeypatch.setenv("CONNECTIONS_TABLE", "connections")
    event = {
        "requestContext": {"routeKey": "$connect", "connectionId": "client-a"},
        "queryStringParameters": {"twin_id": str(twin_id)},
    }
    for headers in ({}, stranger):
        assert (
            await asyncio.to_thread(
                aws_runtime.websocket_handler, event | {"headers": headers}, None
            )
        )["statusCode"] == 403
    assert not stored
    assert (
        await asyncio.to_thread(aws_runtime.websocket_handler, event | {"headers": auth}, None)
    )["statusCode"] == 200
    assert stored[0]["Item"]["twin_id"] == {"S": str(twin_id)}
    assert auth["X-API-Key"] not in json.dumps(stored)
    event["requestContext"]["routeKey"] = "$disconnect"
    aws_runtime.websocket_handler(event, None)
    assert stored[-1]["Key"] == {"connection_id": {"S": "client-a"}}


async def test_cloud_batch_commits_valid_sibling_and_retries_delivery(
    harness, make_key, monkeypatch
):
    from datetime import UTC, datetime, timedelta

    from app.db.models import TelemetrySample
    from app.services.run_merger import compile_run
    from scripts.seed_m2 import create_seed_recipes, recipes_present
    from scripts.seed_m3_diets import seed_diets
    from scripts.seed_m4_ops import demo_registry, sample_orders, topology

    app, _, _ = harness
    owner, _ = await make_key("cloud test")
    secret = b"local-telemetry-test-secret-" * 2
    client = demo_registry()
    twin_id = uuid4()
    async with app.state.sessions.begin() as db:
        if not await recipes_present(db):
            await create_seed_recipes(db, client, owner)
        await seed_diets(db)
        twin = topology(client).record(owner, twin_id)
        db.add(twin)
        await db.flush()
        orders = await sample_orders(db, owner, secret, datetime.now(UTC) + timedelta(days=1))
        run = await compile_run(db, twin, orders, client, secret, owner)
        node = next(
            n
            for n in run.merged_graph_jsonb["nodes"]
            if n.get("step", {}).get("node_id") == "roast"
        )
        _, raw = next(thermal_ramp(run.id, node["id"], node["station_id"], datetime.now(UTC)))
    good = {
        "messageId": "ok",
        "body": json.dumps({**raw, "twin_id": str(twin_id), "broker_ts": 123}),
    }
    other = {"messageId": "wrong-twin", "body": json.dumps({**raw, "twin_id": str(uuid4())})}
    invalid = {"messageId": "bad", "body": "{}"}
    delivered = []
    monkeypatch.setattr(aws_runtime, "settings", lambda: app.state.settings)
    monkeypatch.setattr(aws_runtime, "broadcast", delivered.append)
    context = SimpleNamespace(get_remaining_time_in_millis=lambda: 60000)
    failed = await aws_runtime.process_records([good, other, invalid], context)
    assert {i["itemIdentifier"] for i in failed["batchItemFailures"]} == {"wrong-twin", "bad"}
    assert delivered == [normalize(twin_id, raw)]
    async with app.state.sessions() as db:
        key = delivered[0].event
        assert await db.get(TelemetrySample, (key.telemetry_event_id, key.observed_at))
    assert await aws_runtime.process_records([good], context) == {"batchItemFailures": []}


def test_database_url_escapes_credentials_and_requires_verified_tls():
    uri = database_url({"username": "lk_app", "password": "a@b:c/d"}, "proxy.internal")
    assert "a%40b%3Ac%2Fd@proxy.internal" in uri
    assert uri.endswith("?ssl=verify-full")
