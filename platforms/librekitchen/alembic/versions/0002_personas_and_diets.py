"""personas and diets.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "diet_protocols",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("canonical_uri", sa.Text(), nullable=False),
        sa.Column("semver", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("track", sa.String(length=32), nullable=False),
        sa.Column("trust_tier", sa.SmallInteger(), nullable=False),
        sa.Column("evidence_grade", sa.String(length=32), nullable=False),
        sa.Column("issuing_body", sa.String(length=200), nullable=False),
        sa.Column("citations_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("attestations_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rules_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("fhir_mappings_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "track <> 'CLINICAL_REMEDIATION' OR (trust_tier = 3 AND "
            "jsonb_array_length(citations_jsonb) >= 1 AND "
            "jsonb_array_length(attestations_jsonb) >= 1)",
            name="diet_clinical_evidence",
        ),
        sa.CheckConstraint(
            "track IN ('CLINICAL_REMEDIATION','PROACTIVE_FLOURISHING')", name="diet_track_valid"
        ),
        sa.CheckConstraint("trust_tier BETWEEN 0 AND 3", name="diet_tier_valid"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("canonical_uri"),
        sa.UniqueConstraint("slug"),
    )
    op.create_table(
        "food_personas",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_subject_id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column(
            "safety_boundaries_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "linked_diet_uris_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "flourishing_goals_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "cultural_household_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "fhir_nutrition_order_refs_jsonb",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["owner_subject_id"],
            ["api_keys.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_food_personas_owner_subject_id"),
        "food_personas",
        ["owner_subject_id"],
        unique=False,
    )
    op.create_table(
        "scoped_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("persona_id", sa.Uuid(), nullable=False),
        sa.Column("audience", sa.String(length=128), nullable=False),
        sa.Column(
            "compiled_constraints_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["persona_id"],
            ["food_personas.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_scoped_tokens_persona_id"), "scoped_tokens", ["persona_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_scoped_tokens_persona_id"), table_name="scoped_tokens")
    op.drop_table("scoped_tokens")
    op.drop_index(op.f("ix_food_personas_owner_subject_id"), table_name="food_personas")
    op.drop_table("food_personas")
    op.drop_table("diet_protocols")
