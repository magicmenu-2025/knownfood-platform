"""Exercise operator grants, HTTP admission and customer-visible balances on PostgreSQL."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from packages.core.models import ApiKey, ApiUsageEvent, CanonicalProduct
from services.api.auth.meter import key_hash, month_start
from services.api.auth.plans import pack_expiry
from services.api.main import create_app
from services.api.provision import grant, prepare
from services.pipelines.seed_local import seed


@pytest.fixture
def manual(api_engine, tmp_path):
    def issue(plan, credits=None):
        grant_id = uuid4()
        path = tmp_path / str(grant_id)
        prepare(plan, path)
        assert path.stat().st_mode & 0o777 == 0o600
        raw = path.read_text().strip()
        with Session(api_engine) as db, db.begin():
            grant(db, grant_id, plan, raw, credits)
        return grant_id, {"X-API-Key": raw}

    return issue


@pytest.mark.parametrize(
    ("plan", "limit", "rpm", "batch"),
    [
        ("starter", 10_000, 60, 50),
        ("growth", 75_000, 300, 100),
        ("scale", 350_000, 600, 100),
        ("enterprise", 1_500_000, 600, 100),
        ("pack-10k", 10_000, 60, 50),
        ("pack-50k", 50_000, 60, 50),
    ],
)
def test_published_grants_and_last_credit(api_engine, manual, plan, limit, rpm, batch):
    key_id, headers = manual(plan)
    prepaid = plan.startswith("pack")
    with TestClient(create_app(api_engine)) as api:

        def balance():
            result = api.get("/v1/keys/usage", headers=headers)
            assert result.status_code == 200
            return result.json()

        info = balance()
        assert (info["plan"], info["remaining"], info["rate_limit_rpm"], info["batch_limit"]) == (
            plan,
            limit,
            rpm,
            batch,
        )
        assert info["monthly_quota"] == (0 if prepaid else limit)
        assert info["credit_period"] == ("prepaid" if prepaid else "calendar_month")
        payload = {"items": [{"gtin": "00000000000000"}] * batch}
        assert api.post("/v1/resolve/batch", headers=headers, json=payload).status_code == 200
        payload["items"].append(payload["items"][0])
        assert api.post("/v1/resolve/batch", headers=headers, json=payload).status_code == 422
        assert balance()["used"] == batch
        with Session(api_engine) as db, db.begin():
            db.add(
                ApiUsageEvent(
                    api_key_id=key_id,
                    request_id=uuid4(),
                    route="fixture",
                    status_code=200,
                    units=limit - batch - 1,
                )
            )
        assert api.get("/v1/search", headers=headers).status_code == 429
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(
                pool.map(lambda _: api.get("/v1/recalls", headers=headers).status_code, range(2))
            )
        assert sorted(statuses) == [200, 429]
        assert balance()["remaining"] == 0 and balance()["used"] == limit


def test_manual_cli_and_metered_routes(api_engine, tmp_path):
    key_file = tmp_path / "paid.key"
    command = [sys.executable, "-m", "services.api.provision"]
    args = ["--plan", "growth", "--key-file", str(key_file)]
    db_env = {**os.environ, "DATABASE_URL": api_engine.url.render_as_string(hide_password=False)}
    subprocess.run([*command, "prepare", *args], check=True)
    key_id = uuid4()
    grant_cmd = [*command, "grant", *args, "--grant-id", str(key_id)]
    raw = key_file.read_text().strip()
    for _ in range(2):
        result = subprocess.run(grant_cmd, env=db_env, check=True, capture_output=True, text=True)
        assert raw not in result.stdout + result.stderr
    with Session(api_engine) as db, db.begin():
        seed(db)
        pid = db.scalar(
            select(CanonicalProduct.id).where(
                CanonicalProduct.canonical_name == "Half & Half Liquid Creamer 10.5%"
            )
        )
        assert db.get(ApiKey, key_id).rd_reviewer_id is None
    headers = {"X-API-Key": raw}
    with TestClient(create_app(api_engine)) as api:

        def check(method, path, status, weight, body=None):
            before = api.get("/v1/keys/usage", headers=headers).json()["used"]
            response = api.request(method, path, json=body, headers=headers)
            assert response.status_code == status, (path, response.text)
            assert api.get("/v1/keys/usage", headers=headers).json()["used"] == before + weight

        check("GET", f"/v1/products/{pid}", 200, 1)
        check("GET", "/v1/products/graph", 404, 1)
        check("GET", "/v1/gs1/01/00012345678905", 200, 1)
        check("GET", "/v1/search?q=creamer", 200, 2)
        check("GET", f"/v1/products/{pid}/graph", 200, 2)
        check("GET", f"/v1/products/{pid}/versions", 200, 2)
        check("GET", "/v1/recalls", 200, 1)
        for count in (1, 2, 3):
            check(
                "POST",
                "/v1/resolve/batch",
                200,
                max(count, 2),
                {
                    "identifiers": [
                        {
                            "identifier_type": "GTIN_14",
                            "identifier_value": "00012345678905",
                            "namespace": "gs1",
                        }
                    ]
                    * count
                },
            )
        for path in ("/v1/specs/KFS-1", "/v1/recipes/analyze", "/v1/ingest/label-photo"):
            check("GET" if "specs" in path else "POST", path, 404, 0)
        assert api.get("/v1/search?include_odbl_fallback=true", headers=headers).status_code == 403


def test_pack_carryover_expiry_and_monthly_reset(api_engine, manual):
    now = datetime.now(UTC)
    prior = month_start(now) - timedelta(days=1)
    with TestClient(create_app(api_engine)) as api:
        for plan, used in [("pack-10k", 7), ("growth", 0)]:
            kid, headers = manual(plan)
            with Session(api_engine) as db, db.begin():
                db.execute(
                    update(ApiKey)
                    .where(ApiKey.id == kid)
                    .values(created_at=prior - timedelta(days=1))
                )
                db.add(
                    ApiUsageEvent(
                        api_key_id=kid,
                        request_id=uuid4(),
                        route="fixture",
                        units=7,
                        occurred_at=prior,
                        status_code=200,
                    )
                )
            info = api.get("/v1/keys/usage", headers=headers).json()
            assert info["used"] == used
            if plan == "pack-10k":
                assert datetime.fromisoformat(info["period_end"]) == pack_expiry(
                    prior - timedelta(days=1)
                )
                with Session(api_engine) as db, db.begin():
                    db.execute(
                        update(ApiKey)
                        .where(ApiKey.id == kid)
                        .values(created_at=now - timedelta(days=367))
                    )
                assert api.get("/v1/recalls", headers=headers).status_code == 403
                assert api.get("/v1/keys/usage", headers=headers).json()["remaining"] == 0
    assert pack_expiry(datetime(2024, 2, 29, tzinfo=UTC)) == datetime(2025, 2, 28, tzinfo=UTC)


def test_replay_cannot_duplicate_change_or_reactivate(api_engine, manual):
    kid, h = manual("enterprise", 2_000_000)
    raw = h["X-API-Key"]
    with Session(api_engine) as db, db.begin():
        with pytest.raises(ValueError):
            grant(db, kid, "enterprise", raw, 1_500_000)
        with pytest.raises(ValueError):
            grant(db, uuid4(), "enterprise", raw, 2_000_000)
        with pytest.raises(ValueError):
            grant(db, kid, "growth", raw, None)
        db.execute(update(ApiKey).where(ApiKey.id == kid).values(status="suspended"))
        with pytest.raises(ValueError):
            grant(db, kid, "enterprise", raw, 2_000_000)
        assert db.scalar(select(func.count()).select_from(ApiKey).where(ApiKey.id == kid)) == 1
    with TestClient(create_app(api_engine)) as api:
        assert api.get("/v1/keys/usage", headers=h).status_code == 401


@pytest.mark.parametrize(
    ("plan", "rpm"),
    [
        ("sandbox", 10),
        ("starter", 60),
        ("growth", 300),
        ("scale", 600),
        ("enterprise", 600),
        ("pack-10k", 60),
        ("pack-50k", 60),
    ],
)
def test_rolling_request_limit_is_independent_of_credit_weight(api_engine, manual, plan, rpm):
    with TestClient(create_app(api_engine)) as api:
        if plan == "sandbox":
            raw = api.post("/v1/keys").json()["api_key"]
            headers = {"X-API-Key": raw}
            with Session(api_engine) as db:
                kid = db.scalar(select(ApiKey.id).where(ApiKey.key_hash == key_hash(raw)))
        else:
            kid, headers = manual(plan)
        with Session(api_engine) as db, db.begin():
            db.add_all(
                [
                    ApiUsageEvent(
                        api_key_id=kid,
                        request_id=uuid4(),
                        route="GET /v1/recalls",
                        units=1,
                        status_code=200,
                    )
                    for _ in range(rpm - 1)
                ]
            )
        assert api.get("/v1/search", headers=headers).status_code == 200
        denied = api.get("/v1/recalls", headers=headers)
        assert denied.status_code == 429 and denied.json()["detail"] == "Rate limit exceeded"
        assert api.get("/v1/keys/usage", headers=headers).json()["used"] == rpm + 1
        with Session(api_engine) as db, db.begin():
            db.execute(
                update(ApiUsageEvent)
                .where(ApiUsageEvent.api_key_id == kid)
                .values(occurred_at=func.now() - timedelta(seconds=61))
            )
        assert api.get("/v1/recalls", headers=headers).status_code == 200


def test_sandbox_monthly_cap_on_preexisting_key(api_engine):
    with TestClient(create_app(api_engine)) as api:
        raw = api.post("/v1/keys").json()["api_key"]
        headers = {"X-API-Key": raw}
        with Session(api_engine) as db, db.begin():
            row = db.scalar(select(ApiKey).where(ApiKey.key_hash == key_hash(raw)))
            # Legacy free keys were stored with these higher limits.
            row.monthly_quota, row.rate_limit_rpm = 5000, 60
            db.add(
                ApiUsageEvent(
                    api_key_id=row.id,
                    request_id=uuid4(),
                    route="fixture",
                    status_code=200,
                    units=500,
                )
            )
        info = api.get("/v1/keys/usage", headers=headers).json()
        assert (info["monthly_quota"], info["rate_limit_rpm"], info["remaining"]) == (500, 10, 0)
        response = api.get("/v1/recalls", headers=headers)
        assert response.status_code == 429 and response.json()["detail"] == "Monthly quota exceeded"
        assert int(response.headers["Retry-After"]) > 0
