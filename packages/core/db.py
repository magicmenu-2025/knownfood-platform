"""Configure an engine per process and a short-lived session per unit of work."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

LOCAL_URL = "postgresql+psycopg://knownfood:knownfood_local@127.0.0.1:5432/knownfood"


def database_url() -> str:
    url = os.environ.get("DATABASE_URL", LOCAL_URL)
    if make_url(url).drivername != "postgresql+psycopg":
        raise ValueError("DATABASE_URL must use postgresql+psycopg")
    return url


def create_db_engine() -> AsyncEngine:
    return create_async_engine(database_url(), pool_pre_ping=True)


@asynccontextmanager
async def session_scope(factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    """Commit on successful exit, roll back on exception, and always release the connection."""
    async with factory.begin() as session:
        yield session
