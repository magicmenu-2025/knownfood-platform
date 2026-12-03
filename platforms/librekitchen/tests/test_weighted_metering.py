import asyncio
import base64
from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from alembic.config import Config
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine
from test_m2_dags import draft, publish
from test_m3_compiler import BOWL, persona_token
from test_m3_compiler import kitchen as _compiler_kitchen
from test_m4_e2e_cloud_kitchen import kitchen as _ops_kitchen

from alembic import command
from app.db.models import ApiKey, ApiUsageEvent, RunGraph
from app.middleware import metering
from app.middleware.metering import issue_api_key
from app.services.dag_compiler import DagCompiler
from app.services.metering_tiers import COMMERCIAL_LICENSE, PUBLIC_LICENSE, ApiTier
from app.services.trust_service import signature_payload
from services.edge_bridge.adapters import normalize

SANDBOX_LICENSE = "CC-BY-SA-4.0-NONCOMMERCIAL"
MISSION_LICENSE = "CC-BY-SA-4.0-MISSION"
compiler_kitchen = _compiler_kitchen
ops_kitchen = _ops_kitchen


def headers(response, used, remaining, license_name, daily=None):
    assert response.headers["X-Credits-Used"] == str(used)
    assert response.headers["X-Credits-Remaining"] == str(remaining)
    assert response.headers["X-Data-License"] == license_name
    assert response.headers.get("X-Credits-Daily-Remaining") == (
        str(daily) if daily is not None else None
    )


@pytest.fixture
def clock(monkeypatch):
    class Clock(datetime):
        current = datetime.now(UTC).replace(day=10, hour=12, minute=0, second=0, microsecond=0)

        @classmethod
        def now(cls, tz=None):
            return cls.current.astimezone(tz)

    monkeypatch.setattr(metering, "datetime", Clock)
    return Clock


def test_weighted_migration_roundtrip(migration_db):
    cfg = Config("alembic.ini")
    cfg.attributes["database_url"] = migration_db
    commons, commercial, custom = [uuid4() for _ in range(3)]
    legacy = [
        (commons, "FREE_COMMONS", 100_000, 12),
        (commercial, "COMMERCIAL_METERED", 1_000_000, 34),
        (custom, "COMMERCIAL_METERED", 780, 56),
    ]

    async def execute(query, parameters=None):
        engine = create_async_engine(migration_db)
        try:
            async with engine.begin() as conn:
                result = await conn.execute(text(query), parameters)
                return result.all() if result.returns_rows else None
        finally:
            await engine.dispose()

    command.upgrade(cfg, "0003")
    version = int(asyncio.run(execute("SHOW server_version_num"))[0][0])
    assert 160000 <= version < 170000
    asyncio.run(
        execute(
            """
            INSERT INTO api_keys
                (id, key_hash, owner_name, tier, monthly_quota, requests_used, usage_month)
            VALUES (:id, :hash, :owner, :tier, :quota, :used, DATE '2026-02-01')
            """,
            [
                dict(id=key_id, hash=key_id.hex, owner=tier, tier=tier, quota=quota, used=used)
                for key_id, tier, quota, used in legacy
            ],
        )
    )

    def check_upgraded():
        rows = asyncio.run(
            execute("""
            SELECT id, tier, monthly_credit_quota, credits_used_month, usage_month,
                   daily_credit_quota, rpm_limit, data_license, prepaid_credit_balance,
                   telemetry_event_counter, credits_used_today, owner_email,
                   pg_typeof(usage_month)::text
            FROM api_keys
        """)
        )
        assert {r[0]: tuple(r[1:8]) for r in rows} == {
            commons: ("SANDBOX", 500, 12, "2026-02", 50, 10, SANDBOX_LICENSE),
            commercial: ("ENTERPRISE", 1_500_000, 34, "2026-02", None, 1200, COMMERCIAL_LICENSE),
            custom: ("ENTERPRISE", 780, 56, "2026-02", None, 1200, COMMERCIAL_LICENSE),
        }
        assert {tuple(r[8:]) for r in rows} == {(0, 0, 0, None, "character")}
        indexes = asyncio.run(
            execute("SELECT indexname FROM pg_indexes WHERE tablename = 'api_usage_events'")
        )
        assert ("ix_api_usage_events_created_at",) in indexes

    command.upgrade(cfg, "0004")
    check_upgraded()
    command.downgrade(cfg, "0003")
    assert set(
        asyncio.run(
            execute("SELECT id, tier, monthly_quota, requests_used, usage_month FROM api_keys")
        )
    ) == {(*row, date(2026, 2, 1)) for row in legacy}
    assert asyncio.run(execute("SELECT to_regclass('api_usage_events')")) == [(None,)]
    command.upgrade(cfg, "head")
    check_upgraded()
    command.check(cfg)


async def test_sandbox_daily_monthly_and_utc_rollover(compiler_kitchen, clock):
    app, http, auth = compiler_kitchen
    _, token = await persona_token(http, auth, [], {})
    body = {"dag_revision": BOWL, "token": token, "servings": 1}
    clock.current += timedelta(days=1)
    for count in range(1, 11):
        response = await http.post("/v1/compile/evaluate", headers=auth, json=body)
        assert response.status_code == 200, response.text
        headers(response, 5, 496 - count * 5, SANDBOX_LICENSE, 50 - count * 5)

    response = await http.post("/v1/compile/evaluate", headers=auth, json=body)
    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "DAILY_CREDIT_QUOTA_EXCEEDED"
    headers(response, 0, 446, SANDBOX_LICENSE, 0)

    clock.current += timedelta(days=1)
    async with app.state.sessions.begin() as db:
        key = await db.scalar(
            select(ApiKey).where(ApiKey.key_hash == metering.key_hash(auth["X-API-Key"]))
        )
        key.usage_month = clock.current.strftime("%Y-%m")
        key.credits_used_month = 495
        key.prepaid_credit_balance = 100
    response = await http.post("/v1/compile/evaluate", headers=auth, json=body)
    assert response.status_code == 200, response.text
    headers(response, 5, 0, SANDBOX_LICENSE, 45)
    response = await http.post("/v1/compile/evaluate", headers=auth, json=body)
    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "MONTHLY_CREDIT_QUOTA_EXCEEDED"
    headers(response, 0, 0, SANDBOX_LICENSE, 45)

    clock.current = clock.current.replace(day=1, hour=0, minute=0, second=0) + timedelta(days=32)
    clock.current = clock.current.replace(day=1)
    response = await http.get("/v1/dags", headers=auth)
    assert response.status_code == 200
    headers(response, 1, 499, SANDBOX_LICENSE, 49)


async def test_rpm_and_anonymous_headers(harness, make_key, clock):
    _, http, _ = harness
    _, auth = await make_key("Sandbox")
    for count in range(1, 11):
        response = await http.get("/v1/dags", headers=auth)
        assert response.status_code == 200
        headers(response, 1, 500 - count, SANDBOX_LICENSE, 50 - count)
    limited = await http.get("/v1/dags", headers=auth)
    assert limited.status_code == 429
    assert limited.json()["detail"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert limited.headers["X-RateLimit-Remaining"] == "0"
    headers(limited, 0, 490, SANDBOX_LICENSE, 40)
    clock.current += timedelta(minutes=1)
    headers(await http.get("/v1/dags", headers=auth), 1, 489, SANDBOX_LICENSE, 39)

    for path in ["/v1/dags", "/v1/diets"]:
        public = await http.get(path)
        assert public.status_code == 200
        headers(public, 0, 0, PUBLIC_LICENSE)
    for status, response in [
        (401, await http.get("/v1/twins")),
        (401, await http.get("/v1/dags", headers={"X-API-Key": "invalid"})),
        (404, await http.get("/v1/dags/not-found", headers=auth)),
    ]:
        assert response.status_code == status
        if status == 401:
            headers(response, 0, 0, "")
        else:
            headers(response, 1, 488, SANDBOX_LICENSE, 38)
    for path in ["/healthz", "/docs", "/openapi.json", "/redoc"]:
        assert (await http.get(path)).status_code == 200


async def test_mission_and_prepaid_fallback(harness, make_key):
    app, http, _ = harness
    _, mission = await make_key("Mission", tier=ApiTier.MISSION_GRANT)
    for count in range(1, 12):
        response = await http.post("/v1/compile/evaluate", headers=mission, json={})
        assert response.status_code == 422
        headers(response, 5, 25_000 - count * 5, MISSION_LICENSE)

    async with app.state.sessions.begin() as db:
        pack, token = await issue_api_key(
            db,
            app.state.settings,
            "Prepaid",
            ApiTier.CREDIT_PACK,
            prepaid_credits=5,
            owner_email="owner@example.com",
        )
        starter, starter_token = await issue_api_key(
            db,
            app.state.settings,
            "Starter",
            ApiTier.STARTER,
            monthly_quota=1,
            prepaid_credits=5,
        )

    response = await http.get("/v1/dags", headers={"X-API-Key": token})
    assert response.status_code == 200
    headers(response, 1, 4, COMMERCIAL_LICENSE)
    response = await http.post("/v1/compile/evaluate", headers={"X-API-Key": token}, json={})
    assert response.status_code == 429
    headers(response, 0, 4, COMMERCIAL_LICENSE)

    response = await http.post(
        "/v1/compile/evaluate", headers={"X-API-Key": starter_token}, json={}
    )
    assert response.status_code == 422
    headers(response, 5, 1, COMMERCIAL_LICENSE)
    async with app.state.sessions() as db:
        pack = await db.get(ApiKey, pack.id)
        starter = await db.get(ApiKey, starter.id)
        assert (
            pack.monthly_credit_quota,
            pack.prepaid_credit_balance,
            pack.credits_used_month,
        ) == (0, 4, 1)
        assert pack.owner_email == "owner@example.com"
        assert (starter.prepaid_credit_balance, starter.credits_used_month) == (1, 5)


async def test_weighted_orders_and_telemetry(ops_kitchen):
    app, http, owner, auth, twin, _, orders = ops_kitchen
    first = await http.post(
        "/v1/runs/compile", headers=auth, json={"twin_id": twin["id"], "orders": orders}
    )
    assert first.status_code == 201, first.text
    headers(first, 10, 24_988, MISSION_LICENSE)
    five = [deepcopy(order) for order in orders + orders[:2]]
    for idx, order in enumerate(five):
        order["order_id"] = f"extra-{idx}"
        order.pop("reservation", None)
    response = await http.post(
        "/v1/runs/compile", headers=auth, json={"twin_id": twin["id"], "orders": five}
    )
    assert response.status_code == 201, response.text
    headers(response, 14, 24_974, MISSION_LICENSE)

    run_id = UUID(first.json()["id"])
    node = next(node for node in first.json()["merged_graph"]["nodes"] if "step" in node)
    start = datetime.now(UTC) - timedelta(minutes=5)
    async with app.state.sessions.begin() as db:
        run = await db.get(RunGraph, run_id)
        run.started_at = start - timedelta(seconds=1)

    samples = [
        normalize(
            UUID(twin["id"]),
            {
                "protocol": "MATTER_1_3",
                "cluster": "TemperatureMeasurement",
                "attribute": "MeasuredValue",
                "value": 5500,
                "run_graph_id": str(run_id),
                "node_id": node["id"],
                "station_id": node["station_id"],
                "sensor_id": "meter-probe",
                "observed_at": (start + timedelta(seconds=i)).isoformat(),
            },
        ).model_dump(mode="json")
        for i in range(200)
    ]
    path = "/v1/telemetry/ingest"
    for events, used, remaining in [
        (samples[:60], 0, 24_974),
        (samples[60:100], 1, 24_973),
        (samples[100:], 1, 24_972),
    ]:
        response = await http.post(path, headers=auth, json={"events": events})
        assert response.status_code == 200, response.text
        assert response.json()["ingested"] == len(events)
        headers(response, used, remaining, MISSION_LICENSE)

    replay = await http.post(path, headers=auth, json=samples[0])
    assert replay.json()["replayed"] is True
    headers(replay, 0, 24_972, MISSION_LICENSE)
    async with app.state.sessions() as db:
        key = await db.get(ApiKey, owner)
        assert key.telemetry_event_counter == 200
        events = (
            await db.scalars(
                select(ApiUsageEvent)
                .where(ApiUsageEvent.api_key_id == owner, ApiUsageEvent.route_key == path)
                .order_by(ApiUsageEvent.created_at)
            )
        ).all()
        assert [event.credits_charged for event in events] == [0, 1, 1, 0]


async def test_server_error_is_not_charged(compiler_kitchen, monkeypatch):
    app, http, auth = compiler_kitchen
    _, token = await persona_token(http, auth, [], {})

    async def fail(*args, **kwargs):
        raise RuntimeError("upstream broke")

    monkeypatch.setattr(DagCompiler, "evaluate_and_adapt", fail)
    response = await http.post(
        "/v1/compile/evaluate", headers=auth, json={"dag_revision": BOWL, "token": token}
    )
    assert response.status_code == 500
    headers(response, 0, 496, SANDBOX_LICENSE, 46)
    async with app.state.sessions() as db:
        event = await db.scalar(
            select(ApiUsageEvent).where(
                ApiUsageEvent.route_key == "/v1/compile/evaluate", ApiUsageEvent.status_code == 500
            )
        )
        assert event.credits_charged == 0


async def test_attestation_waiver_after_quota_is_used(harness, make_key):
    app, http, _ = harness
    _, author = await make_key("Author")
    revision = (await publish(http, author, draft()))["revision"]
    private_key = Ed25519PrivateKey.generate()
    pem = (
        private_key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )
    signer_id, signer = await make_key("Reviewer", quota=2, role="CULINARY_REVIEWER", pem=pem)
    path = f"/v1/revisions/{revision['id']}/attest"
    denied = await http.post(path, headers=signer, json={})
    assert denied.status_code == 422
    headers(denied, 2, 0, SANDBOX_LICENSE, 48)

    scope = {"assertions": ["recipe execution reviewed"]}
    signature = private_key.sign(signature_payload(revision["content_hash_sha256"], scope))
    response = await http.post(
        path,
        headers=signer,
        json={
            "signature_b64": base64.b64encode(signature).decode(),
            "scope_jsonb": scope,
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["trust_tier"] == 3
    headers(response, 0, 0, SANDBOX_LICENSE, 48)
    async with app.state.sessions() as db:
        event = await db.scalar(
            select(ApiUsageEvent).where(
                ApiUsageEvent.api_key_id == signer_id, ApiUsageEvent.status_code == 201
            )
        )
        assert (event.route_key, event.waiver_reason, event.credits_charged) == (
            "/v1/revisions/{rev_id}/attest",
            "CONTRIBUTE_TO_EARN",
            0,
        )
