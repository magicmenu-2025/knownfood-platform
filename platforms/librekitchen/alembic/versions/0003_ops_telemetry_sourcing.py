"""ops telemetry sourcing.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "kitchen_twins",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("kitchen_type", sa.String(length=80), nullable=False),
        sa.Column("gln", sa.String(length=13), nullable=False),
        sa.Column("geo_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("zones_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("equipment_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("inventory_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["api_keys.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_kitchen_twins_owner_id"), "kitchen_twins", ["owner_id"], unique=False)
    op.create_table(
        "run_graphs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("twin_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("source_orders_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("merged_graph_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("sourcing_plan_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "receiving_traceability_refs_jsonb",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["twin_id"],
            ["kitchen_twins.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_run_graphs_twin_id"), "run_graphs", ["twin_id"], unique=False)
    op.create_table(
        "compliance_assertions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_graph_id", sa.Uuid(), nullable=False),
        sa.Column("run_node_id", sa.String(length=128), nullable=False),
        sa.Column("assertion_type", sa.String(length=64), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("evidence_window_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("proof_hash_sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "evaluated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["run_graph_id"],
            ["run_graphs.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("proof_hash_sha256"),
    )
    op.create_index(
        op.f("ix_compliance_assertions_run_graph_id"),
        "compliance_assertions",
        ["run_graph_id"],
        unique=False,
    )
    op.create_table(
        "reservation_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("twin_id", sa.Uuid(), nullable=False),
        sa.Column("run_graph_id", sa.Uuid(), nullable=False),
        sa.Column("reservation_ref", sa.String(length=128), nullable=False),
        sa.Column("dag_revision_id", sa.Uuid(), nullable=False),
        sa.Column("scoped_token_id", sa.Uuid(), nullable=False),
        sa.Column("party_size", sa.Integer(), nullable=False),
        sa.Column("servings", sa.Float(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pricing_model", sa.String(length=32), nullable=False),
        sa.Column("guest_sourcing_surcharge_cents", sa.Integer(), nullable=False),
        sa.Column("restaurant_fee_cents", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("prep_card_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "pricing_model IN ('ZERO_GUEST_FEE','HYBRID_SPLIT','PREPAID_EXPERIENCE')"
        ),
        sa.ForeignKeyConstraint(
            ["dag_revision_id"],
            ["dag_revisions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["run_graph_id"],
            ["run_graphs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["scoped_token_id"],
            ["scoped_tokens.id"],
        ),
        sa.ForeignKeyConstraint(
            ["twin_id"],
            ["kitchen_twins.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("twin_id", "reservation_ref"),
    )
    op.create_table(
        "telemetry_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("twin_id", sa.Uuid(), nullable=False),
        sa.Column("run_graph_id", sa.Uuid(), nullable=False),
        sa.Column("run_node_id", sa.String(length=128), nullable=False),
        sa.Column("sensor_id", sa.String(length=128), nullable=False),
        sa.Column("sample_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["run_graph_id"],
            ["run_graphs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["twin_id"],
            ["kitchen_twins.id"],
        ),
        sa.PrimaryKeyConstraint("id", "ts"),
        postgresql_partition_by="RANGE (ts)",
    )
    op.create_index(
        "ix_telemetry_twin_run_time",
        "telemetry_events",
        ["twin_id", "run_graph_id", sa.literal_column("ts DESC")],
        unique=False,
    )

    op.execute("""
        CREATE FUNCTION ensure_telemetry_month(day date) RETURNS void
        LANGUAGE plpgsql SET timezone = 'UTC' AS $$
        DECLARE
            lo date := date_trunc('month', day)::date;
            hi date := (lo + interval '1 month')::date;
            child text := 'telemetry_events_' || to_char(lo, 'YYYYMM');
        BEGIN
            IF to_regclass(child) IS NULL THEN
                PERFORM pg_advisory_xact_lock(30200, 4);
                IF to_regclass(child) IS NULL THEN
                    EXECUTE format('CREATE TABLE %I PARTITION OF telemetry_events '
                                   'FOR VALUES FROM (%L) TO (%L)', child, lo, hi);
                END IF;
            END IF;
        END $$""")
    op.execute("""
        SELECT ensure_telemetry_month((date_trunc('month', now() AT TIME ZONE 'UTC')
               + i * interval '1 month')::date) FROM generate_series(0, 3) AS i
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION ensure_telemetry_month(date)")
    op.drop_index("ix_telemetry_twin_run_time", table_name="telemetry_events")
    op.drop_table("telemetry_events")
    op.drop_table("reservation_requests")
    op.drop_index(op.f("ix_compliance_assertions_run_graph_id"), table_name="compliance_assertions")
    op.drop_table("compliance_assertions")
    op.drop_index(op.f("ix_run_graphs_twin_id"), table_name="run_graphs")
    op.drop_table("run_graphs")
    op.drop_index(op.f("ix_kitchen_twins_owner_id"), table_name="kitchen_twins")
    op.drop_table("kitchen_twins")
