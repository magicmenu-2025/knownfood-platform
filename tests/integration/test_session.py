import asyncio
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from packages.core.db import create_db_engine, session_scope
from packages.core.models import Brand


def test_async_session_commit_and_rollback(db_engine, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", db_engine.url.render_as_string(hide_password=False))

    async def exercise():
        engine = create_db_engine()
        factory = async_sessionmaker(engine)
        name = uuid4().hex
        try:
            async with session_scope(factory) as session:
                session.add(Brand(canonical_name=name))
            try:
                async with session_scope(factory) as session:
                    session.add(Brand(canonical_name=name + "-discard"))
                    await session.flush()
                    raise RuntimeError("aborted transaction")
            except RuntimeError as exc:
                assert str(exc) == "aborted transaction"
            async with session_scope(factory) as session:
                count = await session.scalar(
                    select(func.count())
                    .select_from(Brand)
                    .where(Brand.canonical_name.in_([name, name + "-discard"]))
                )
                assert count == 1
        finally:
            await engine.dispose()

    asyncio.run(exercise())
