"""Add reviewer identity and versioned clinical decision audit records."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None
CORE = "canonical_core"


def upgrade() -> None:
    op.drop_constraint("verificationtier", "allergen_assessments", schema=CORE, type_="check")
    op.create_check_constraint(
        "verificationtier",
        "allergen_assessments",
        "verification_tier IN ('source_reported', 'verified', 'brand_attested', 'rd_reviewed')",
        schema=CORE,
    )
    op.drop_constraint(
        "ck_free_from_verification", "allergen_assessments", schema=CORE, type_="check"
    )
    op.create_check_constraint(
        "ck_free_from_verification",
        "allergen_assessments",
        "state <> 'VERIFIED_FREE_FROM' OR verification_tier IN ('verified', 'brand_attested', 'rd_reviewed')",
        schema=CORE,
    )
    op.add_column(
        "product_formulations", sa.Column("source_content_hash", sa.String()), schema=CORE
    )
    op.add_column(
        "product_formulations",
        sa.Column("source_evidence_id", sa.Uuid(), sa.ForeignKey(f"{CORE}.evidence_artifacts.id")),
        schema=CORE,
    )
    op.add_column("api_keys", sa.Column("rd_reviewer_id", sa.String()), schema=CORE)
    for field, target in (
        ("previous_formulation_id", "product_formulations"),
        ("resulting_formulation_id", "product_formulations"),
        ("evidence_id", "evidence_artifacts"),
    ):
        op.add_column(
            "review_decisions",
            sa.Column(field, sa.Uuid(), sa.ForeignKey(f"{CORE}.{target}.id")),
            schema=CORE,
        )
    op.add_column("review_decisions", sa.Column("changes_jsonb", JSONB()), schema=CORE)
    op.execute("""CREATE TRIGGER reject_rewrite BEFORE UPDATE OR DELETE OR TRUNCATE
        ON canonical_core.review_decisions FOR EACH STATEMENT
        EXECUTE FUNCTION canonical_core.reject_rewrite()""")


def downgrade() -> None:
    op.execute("DROP TRIGGER reject_rewrite ON canonical_core.review_decisions")
    for field in (
        "changes_jsonb",
        "evidence_id",
        "resulting_formulation_id",
        "previous_formulation_id",
    ):
        op.drop_column("review_decisions", field, schema=CORE)
    op.drop_column("product_formulations", "source_evidence_id", schema=CORE)
    op.drop_column("product_formulations", "source_content_hash", schema=CORE)
    op.drop_column("api_keys", "rd_reviewer_id", schema=CORE)
    op.execute("ALTER TABLE canonical_core.allergen_assessments DISABLE TRIGGER reject_rewrite")
    op.execute("""UPDATE canonical_core.allergen_assessments SET verification_tier = 'verified'
        WHERE verification_tier IN ('rd_reviewed','brand_attested')""")
    op.execute("ALTER TABLE canonical_core.allergen_assessments ENABLE TRIGGER reject_rewrite")
    op.drop_constraint(
        "ck_free_from_verification", "allergen_assessments", schema=CORE, type_="check"
    )
    op.create_check_constraint(
        "ck_free_from_verification",
        "allergen_assessments",
        "state <> 'VERIFIED_FREE_FROM' OR verification_tier = 'verified'",
        schema=CORE,
    )
    op.drop_constraint("verificationtier", "allergen_assessments", schema=CORE, type_="check")
    op.create_check_constraint(
        "verificationtier",
        "allergen_assessments",
        "verification_tier IN ('source_reported','verified')",
        schema=CORE,
    )
