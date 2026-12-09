"""Exercise real migrations in uniquely named disposable databases on a test server."""

import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.orm import Session

from packages.core.db import LOCAL_URL
from packages.core.enums import ItemDomain, LicenseTier
from packages.core.models import CanonicalProduct, ProductFormulation
from packages.core.schemas import NutritionProfile

ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def disposable_database() -> Iterator[URL]:
    admin = make_url(os.environ.get("TEST_DATABASE_ADMIN_URL", LOCAL_URL)).set(database="postgres")
    name = f"knownfood_test_{uuid4().hex}"
    engine = sa.create_engine(admin, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql(f"CREATE DATABASE {name} TEMPLATE template0")
            try:
                yield admin.set(database=name)
            finally:
                conn.exec_driver_sql(f"DROP DATABASE {name} WITH (FORCE)")
    finally:
        engine.dispose()


def migrate(url: URL, *args: str) -> None:
    env = {**os.environ, "DATABASE_URL": url.render_as_string(hide_password=False)}
    subprocess.run([sys.executable, "-m", "alembic", *args], env=env, cwd=ROOT, check=True)


@contextmanager
def migrated_engine() -> Iterator[Engine]:
    with disposable_database() as url:
        migrate(url, "upgrade", "head")
        engine = sa.create_engine(url)
        try:
            yield engine
        finally:
            engine.dispose()


@pytest.fixture(scope="session")
def db_engine() -> Iterator[Engine]:
    with migrated_engine() as engine:
        yield engine


@pytest.fixture(scope="module")
def api_engine() -> Iterator[Engine]:
    with migrated_engine() as engine:
        yield engine


@pytest.fixture
def db(db_engine: Engine) -> Iterator[Session]:
    with db_engine.connect() as conn, conn.begin() as txn:
        with Session(conn, join_transaction_mode="create_savepoint") as session:
            yield session
        txn.rollback()


@pytest.fixture
def formulation(db: Session) -> ProductFormulation:
    product = CanonicalProduct(
        slug=uuid4().hex, canonical_name="Shelf-stable soup", item_domain=ItemDomain.FOOD
    )
    db.add(product)
    db.flush()
    row = ProductFormulation(
        product_id=product.id,
        version_num=1,
        nutrition_jsonb=NutritionProfile().model_dump(),
        storage_profile_jsonb={},
        packaging_hierarchy_jsonb={},
        license_tier=LicenseTier.PUBLIC_FACTUAL_CLEAN,
        content_hash="first",
    )
    db.add(row)
    db.flush()
    return row
