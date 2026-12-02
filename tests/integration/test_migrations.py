import sqlalchemy as sa
from sqlalchemy.orm import Session

from packages.core.enums import ItemDomain
from packages.core.models import Base, CanonicalProduct

from .conftest import disposable_database, migrate


def test_postgres16_upgrade_downgrade_upgrade():
    with disposable_database() as url:
        engine = sa.create_engine(url)
        try:
            with engine.connect() as conn:
                assert (
                    int(conn.exec_driver_sql("SHOW server_version_num").scalar_one()) // 10000 == 16
                )
            migrate(url, "upgrade", "0002")
            with Session(engine) as db, db.begin():
                product = CanonicalProduct(
                    slug="before-supply-migration",
                    canonical_name="Existing synthetic product",
                    item_domain=ItemDomain.FOOD,
                )
                db.add(product)
                db.flush()
                product_id = product.id
            migrate(url, "upgrade", "head")
            with Session(engine) as db:
                assert (
                    db.get(CanonicalProduct, product_id).canonical_name
                    == "Existing synthetic product"
                )
            with engine.connect() as conn:
                inspector = sa.inspect(conn)
                for schema in ("canonical_core", "odbl_isolated"):
                    assert set(inspector.get_table_names(schema=schema)) == {
                        t.name for t in Base.metadata.tables.values() if t.schema == schema
                    }
                assert {"vector", "pg_trgm"} <= set(
                    conn.exec_driver_sql("SELECT extname FROM pg_extension").scalars()
                )
            migrate(url, "downgrade", "0002")
            with Session(engine) as db:
                assert (
                    db.get(CanonicalProduct, product_id).canonical_name
                    == "Existing synthetic product"
                )
                tables = sa.inspect(db.connection()).get_table_names(schema="canonical_core")
                assert {"supplier_offers", "traceability_events"}.isdisjoint(tables)
            migrate(url, "downgrade", "base")
            with engine.connect() as conn:
                assert {"canonical_core", "odbl_isolated"}.isdisjoint(
                    sa.inspect(conn).get_schema_names()
                )
            migrate(url, "upgrade", "head")
            migrate(url, "check")
        finally:
            engine.dispose()
