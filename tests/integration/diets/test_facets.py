from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from packages.core.models import Base, ProductFormulation
from services.pipelines.backfill_diet_facets import backfill
from services.pipelines.seed_local import seed


def test_backfill_restart_and_immutable_version(db_engine):
    with db_engine.connect() as conn, conn.begin() as transaction:
        with Session(conn, join_transaction_mode="create_savepoint") as session:
            with session.begin():
                seed(session)
                ids = list(session.scalars(sa.select(ProductFormulation.id)))
            assert backfill(session, 2) > 2
            assert backfill(session, 1) == 0
            with session.begin():
                assert set(ids) == set(session.scalars(sa.select(ProductFormulation.id)))
                current = session.scalars(
                    sa.select(ProductFormulation).where(ProductFormulation.is_current)
                ).first()
                assert current.diet_additive_flags_jsonb["rule_version"] == "diet_facets_v2"
                with pytest.raises(IntegrityError), session.begin_nested():
                    current.content_hash = "modified"
                    session.flush()
        transaction.rollback()


def test_application_grants(db):
    # Substitute transaction-local test role names so shared development roles are untouched.
    import uuid

    names = {role: f"diet_{role}_{uuid.uuid4().hex[:8]}" for role in ("api", "ingest")}
    for name in names.values():
        db.execute(sa.text(f"CREATE ROLE {name}"))
    grants = (
        Path(__file__).resolve().parents[3] / "infra/postgres/application-grants.sql"
    ).read_text()
    db_name = db.scalar(sa.text("SELECT current_database()"))
    grants = grants.replace("DATABASE knownfood ", f'DATABASE "{db_name}" ')
    for role, name in names.items():
        grants = grants.replace("knownfood_" + role, name)
    grants = "\n".join(
        line
        for line in grants.splitlines()
        if not line.startswith("--") and line not in ("BEGIN;", "COMMIT;")
    )
    for statement in grants.split(";"):
        if statement.strip():
            db.execute(sa.text(statement))
    for role, name in names.items():
        for table in Base.metadata.tables.values():
            if table.name.startswith("diet_") or table.name == "product_diet_evaluations":
                for privilege in (
                    "SELECT",
                    "INSERT",
                    "UPDATE",
                    "DELETE",
                    "TRUNCATE",
                    "REFERENCES",
                    "TRIGGER",
                ):
                    allowed = privilege == "SELECT" or (
                        privilege in {"INSERT", "UPDATE"}
                        and (role == "ingest" or table.name == "product_diet_evaluations")
                    )
                    assert (
                        db.scalar(
                            sa.text("SELECT has_table_privilege(:r,:t,:p)"),
                            {"r": name, "t": table.fullname, "p": privilege},
                        )
                        == allowed
                    )
        assert not db.scalar(
            sa.text("SELECT has_schema_privilege(:r, 'odbl_isolated','USAGE,CREATE')"), {"r": name}
        )
        assert not db.scalar(
            sa.text(
                "SELECT has_table_privilege(:r, 'odbl_isolated.off_products','SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')"
            ),
            {"r": name},
        )
        for t in ("evidence_artifacts", "review_decisions"):
            assert not db.scalar(
                sa.text("SELECT has_table_privilege(:r,:t,'DELETE,TRUNCATE')"),
                {"r": name, "t": "canonical_core." + t},
            )
    db.execute(sa.text("SET LOCAL ROLE " + names["ingest"]))
    db.execute(
        sa.text(
            "UPDATE canonical_core.product_formulations SET diet_additive_flags_jsonb = NULL WHERE false"
        )
    )
