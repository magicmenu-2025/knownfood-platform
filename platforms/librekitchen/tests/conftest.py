import asyncio
import os
from contextlib import contextmanager
from ipaddress import IPv6Address
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from alembic import command
from app.config import Settings
from app.main import create_app
from app.middleware.metering import ApiTier, issue_api_key
from scripts.seed_m2 import demo_client

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def isolated_database():
    admin_url = make_url(os.getenv("TEST_DATABASE_URL") or Settings().database_url)
    name = f"lk_test_{uuid4().hex}"
    test_url = admin_url.set(database=name).render_as_string(hide_password=False)

    async def manage(statement):
        engine = create_async_engine(admin_url, isolation_level="AUTOCOMMIT", poolclass=NullPool)
        try:
            async with engine.connect() as connection:
                await connection.execute(text(statement))
        finally:
            await engine.dispose()

    asyncio.run(manage(f'CREATE DATABASE "{name}"'))
    try:
        yield test_url
    finally:
        asyncio.run(manage(f'DROP DATABASE "{name}" WITH (FORCE)'))


@pytest.fixture(scope="session")
def test_db():
    with isolated_database() as test_url:
        config = Config(str(ROOT / "alembic.ini"))
        config.attributes["database_url"] = test_url
        command.upgrade(config, "head")
        yield test_url


@pytest.fixture
def migration_db():
    with isolated_database() as url:
        yield url


@pytest.fixture
async def harness(test_db):
    settings = Settings(database_url=test_db, anonymous_monthly_quota=8)
    knownfood = demo_client()
    app = create_app(settings, knownfood)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, client=(str(IPv6Address(uuid4().int)), 51000)),
            base_url="http://test",
        ) as http:
            yield app, http, knownfood


@pytest.fixture
def make_key(harness):
    app, _, _ = harness

    async def provision(owner, tier=ApiTier.FREE_COMMONS, quota=None, role=None, pem=None):
        async with app.state.sessions.begin() as db:
            entry, raw = await issue_api_key(db, app.state.settings, owner, tier, quota, role, pem)
        return entry.id, {"X-API-Key": raw}

    return provision
