"""Index active sitemap and evidence lookups, checkpoint source replay, order daily estimates."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None
CORE = "canonical_core"


def upgrade() -> None:
    for name, cols, included in (
        ("ix_active_sitemap", ["created_at", "id"], ["slug", "updated_at"]),
        ("ix_active_modified", ["updated_at"], []),
    ):
        op.create_index(
            name,
            "canonical_products",
            cols,
            schema=CORE,
            postgresql_include=included,
            postgresql_where=sa.text("status = 'active'"),
        )
    op.create_index(
        "ix_evidence_replay",
        "evidence_artifacts",
        ["checksum", sa.text("md5(raw_excerpt_jsonb::text)")],
        schema=CORE,
    )
    op.create_table(
        "ingest_checkpoints",
        sa.Column("source_url", sa.Text, primary_key=True),
        sa.Column("checksum", sa.Text, primary_key=True),
        sa.Column("processed", sa.BigInteger, nullable=False),
        schema=CORE,
    )
    op.add_column(
        "price_estimates",
        sa.Column(
            "recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        schema=CORE,
    )


def downgrade() -> None:
    op.drop_column("price_estimates", "recorded_at", schema=CORE)
    op.drop_table("ingest_checkpoints", schema=CORE)
    for index, table in (
        ("ix_evidence_replay", "evidence_artifacts"),
        ("ix_active_modified", "canonical_products"),
        ("ix_active_sitemap", "canonical_products"),
    ):
        op.drop_index(index, table_name=table, schema=CORE)
