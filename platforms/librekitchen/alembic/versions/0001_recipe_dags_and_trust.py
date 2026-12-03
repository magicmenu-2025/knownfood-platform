"""recipe dags and trust.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "anonymous_usage",
        sa.Column("ip_hash", sa.String(length=64), nullable=False),
        sa.Column("usage_month", sa.Date(), nullable=False),
        sa.Column("requests_used", sa.Integer(), nullable=False),
        sa.CheckConstraint("requests_used > 0", name="anonymous_usage_positive"),
        sa.PrimaryKeyConstraint("ip_hash", "usage_month"),
    )
    op.create_index("ix_anonymous_usage_month", "anonymous_usage", ["usage_month"], unique=False)
    op.create_table(
        "api_keys",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("owner_name", sa.String(length=200), nullable=False),
        sa.Column("tier", sa.String(length=24), nullable=False),
        sa.Column("monthly_quota", sa.Integer(), nullable=False),
        sa.Column("requests_used", sa.Integer(), server_default="0", nullable=False),
        sa.Column("usage_month", sa.Date(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("signer_role", sa.String(length=80), nullable=True),
        sa.Column("public_key_pem", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tier IN ('FREE_COMMONS', 'COMMERCIAL_METERED')", name="api_keys_tier_valid"
        ),
        sa.CheckConstraint(
            "(signer_role IS NULL) = (public_key_pem IS NULL)", name="api_keys_signer_pair"
        ),
        sa.CheckConstraint("monthly_quota > 0 AND requests_used >= 0", name="api_keys_usage_valid"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key_hash"),
    )
    op.create_table(
        "recipe_dags",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("canonical_uri", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("parent_dag_id", sa.Uuid(), nullable=True),
        sa.Column("fork_base_revision_id", sa.Uuid(), nullable=True),
        sa.Column("current_revision_id", sa.Uuid(), nullable=True),
        sa.Column("license", sa.String(length=16), server_default="CC-BY-SA-4.0", nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(parent_dag_id IS NULL) = (fork_base_revision_id IS NULL)", name="dag_fork_pair"
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["api_keys.id"],
        ),
        sa.ForeignKeyConstraint(
            ["parent_dag_id"],
            ["recipe_dags.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("canonical_uri"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index(
        op.f("ix_recipe_dags_parent_dag_id"), "recipe_dags", ["parent_dag_id"], unique=False
    )
    op.create_table(
        "dag_revisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dag_id", sa.Uuid(), nullable=False),
        sa.Column("semver", sa.String(length=100), nullable=False),
        sa.Column("content_hash_sha256", sa.String(length=64), nullable=False),
        sa.Column("base_servings", sa.Double(), nullable=False),
        sa.Column("graph_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("trust_tier", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("lint_report_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "rollup_nutrition_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "rollup_allergens_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("avg_rating", sa.Float(), server_default="0", nullable=False),
        sa.Column("rating_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("base_servings > 0", name="dag_revision_servings_positive"),
        sa.CheckConstraint(
            "rating_count >= 0 AND avg_rating BETWEEN 0 AND 5", name="dag_revision_rating_valid"
        ),
        sa.CheckConstraint("trust_tier BETWEEN 0 AND 3", name="dag_revision_trust_valid"),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["api_keys.id"],
        ),
        sa.ForeignKeyConstraint(
            ["dag_id"],
            ["recipe_dags.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("content_hash_sha256"),
        sa.UniqueConstraint("dag_id", "id", name="uq_dag_revision_dag_id"),
        sa.UniqueConstraint("dag_id", "semver", name="uq_dag_revision_semver"),
    )
    op.create_foreign_key(
        "fk_dag_current_revision",
        "recipe_dags",
        "dag_revisions",
        ["id", "current_revision_id"],
        ["dag_id", "id"],
    )
    op.create_foreign_key(
        "fk_dag_fork_base",
        "recipe_dags",
        "dag_revisions",
        ["parent_dag_id", "fork_base_revision_id"],
        ["dag_id", "id"],
    )
    op.create_index(
        "ix_dag_revisions_allergens_gin",
        "dag_revisions",
        ["rollup_allergens_jsonb"],
        unique=False,
        postgresql_using="gin",
    )
    op.create_index(
        "ix_dag_revisions_graph_gin",
        "dag_revisions",
        ["graph_jsonb"],
        unique=False,
        postgresql_using="gin",
    )
    op.create_index(
        op.f("ix_dag_revisions_trust_tier"), "dag_revisions", ["trust_tier"], unique=False
    )
    op.create_table(
        "dag_pull_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("target_dag_id", sa.Uuid(), nullable=False),
        sa.Column("source_revision_id", sa.Uuid(), nullable=False),
        sa.Column("target_base_revision_id", sa.Uuid(), nullable=False),
        sa.Column("merged_revision_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=8), server_default="OPEN", nullable=False),
        sa.Column("diff_summary_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("opened_by", sa.Uuid(), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('OPEN', 'MERGED', 'REJECTED')", name="dag_pr_status_valid"),
        sa.ForeignKeyConstraint(
            ["merged_revision_id"],
            ["dag_revisions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["opened_by"],
            ["api_keys.id"],
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_id"],
            ["api_keys.id"],
        ),
        sa.ForeignKeyConstraint(
            ["source_revision_id"],
            ["dag_revisions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["target_base_revision_id"],
            ["dag_revisions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["target_dag_id"],
            ["recipe_dags.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_dag_pull_requests_target_status",
        "dag_pull_requests",
        ["target_dag_id", "status"],
        unique=False,
    )
    op.create_index(
        "uq_dag_pull_requests_open_source",
        "dag_pull_requests",
        ["target_dag_id", "source_revision_id"],
        unique=True,
        postgresql_where=sa.text("status = 'OPEN'"),
    )
    op.create_table(
        "dag_ratings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="dag_ratings_value_valid"),
        sa.ForeignKeyConstraint(
            ["revision_id"],
            ["dag_revisions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["api_keys.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("revision_id", "user_id", name="uq_dag_ratings_revision_user"),
    )
    op.create_table(
        "telemetry_proofs",
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("run_graph_id", sa.Uuid(), nullable=False),
        sa.Column("assertion_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["revision_id"],
            ["dag_revisions.id"],
        ),
        sa.PrimaryKeyConstraint("revision_id"),
    )
    op.create_table(
        "trust_attestations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("signer_id", sa.Uuid(), nullable=False),
        sa.Column("signer_role", sa.String(length=80), nullable=False),
        sa.Column("public_key_pem", sa.Text(), nullable=False),
        sa.Column("signature_b64", sa.String(length=88), nullable=False),
        sa.Column("scope_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "signed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["revision_id"],
            ["dag_revisions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["signer_id"],
            ["api_keys.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("revision_id", "signer_id", "signature_b64", name="uq_attestation"),
    )
    op.create_index(
        "ix_trust_attestations_signer_id", "trust_attestations", ["signer_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_trust_attestations_signer_id", table_name="trust_attestations")
    op.drop_table("trust_attestations")
    op.drop_table("telemetry_proofs")
    op.drop_table("dag_ratings")
    op.drop_index(
        "uq_dag_pull_requests_open_source",
        table_name="dag_pull_requests",
        postgresql_where=sa.text("status = 'OPEN'"),
    )
    op.drop_index("ix_dag_pull_requests_target_status", table_name="dag_pull_requests")
    op.drop_table("dag_pull_requests")
    op.drop_index(op.f("ix_dag_revisions_trust_tier"), table_name="dag_revisions")
    op.drop_index("ix_dag_revisions_graph_gin", table_name="dag_revisions", postgresql_using="gin")
    op.drop_index(
        "ix_dag_revisions_allergens_gin", table_name="dag_revisions", postgresql_using="gin"
    )
    op.drop_constraint("fk_dag_fork_base", "recipe_dags", type_="foreignkey")
    op.drop_constraint("fk_dag_current_revision", "recipe_dags", type_="foreignkey")
    op.drop_table("dag_revisions")
    op.drop_index(op.f("ix_recipe_dags_parent_dag_id"), table_name="recipe_dags")
    op.drop_table("recipe_dags")
    op.drop_table("api_keys")
    op.drop_index("ix_anonymous_usage_month", table_name="anonymous_usage")
    op.drop_table("anonymous_usage")
