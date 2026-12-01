import sqlalchemy as sa

from packages.core.models import Base

from .conftest import disposable_database, migrate


def test_postgres16_upgrade_downgrade_upgrade():
    with disposable_database() as url:
        engine = sa.create_engine(url)
        try:
            with engine.connect() as conn:
                assert (
                    int(conn.exec_driver_sql("SHOW server_version_num").scalar_one()) // 10000 == 16
                )
            migrate(url, "upgrade", "head")
            with engine.connect() as conn:
                inspector = sa.inspect(conn)
                for schema in ("canonical_core", "odbl_isolated"):
                    assert set(inspector.get_table_names(schema=schema)) == {
                        t.name for t in Base.metadata.tables.values() if t.schema == schema
                    }
                assert {"vector", "pg_trgm"} <= set(
                    conn.exec_driver_sql("SELECT extname FROM pg_extension").scalars()
                )
            migrate(url, "downgrade", "base")
            with engine.connect() as conn:
                assert {"canonical_core", "odbl_isolated"}.isdisjoint(
                    sa.inspect(conn).get_schema_names()
                )
            migrate(url, "upgrade", "head")
            migrate(url, "check")
        finally:
            engine.dispose()
