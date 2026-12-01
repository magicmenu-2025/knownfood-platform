"""knownfood foundation

Revision ID: 0001
Revises:
Create Date: 2026-12-01 14:41:14.824924

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Install extensions, graph storage, and database-enforced write boundaries."""
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE SCHEMA canonical_core")
    op.execute("CREATE SCHEMA odbl_isolated")
    op.execute("REVOKE ALL ON SCHEMA odbl_isolated FROM PUBLIC")
    op.create_table(
        "api_keys",
        sa.Column("key_hash", sa.String(), nullable=False),
        sa.Column("prefix", sa.String(), nullable=False),
        sa.Column(
            "tier",
            sa.Enum(
                "FREE",
                "DEV",
                "ENTERPRISE",
                name="apitier",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("monthly_quota", sa.Integer(), nullable=False),
        sa.Column("rate_limit_rpm", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(), server_default="active", nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("status IN ('active','revoked','suspended')", name="ck_key_status"),
        sa.CheckConstraint("monthly_quota >= 0 AND rate_limit_rpm > 0", name="ck_key_limits"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key_hash"),
        schema="canonical_core",
    )
    op.create_index(
        op.f("ix_canonical_core_api_keys_prefix"),
        "api_keys",
        ["prefix"],
        unique=False,
        schema="canonical_core",
    )
    op.create_table(
        "brands",
        sa.Column("canonical_name", sa.String(), nullable=False),
        sa.Column(
            "normalized_aliases", postgresql.ARRAY(sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("canonical_name"),
        schema="canonical_core",
    )
    op.create_table(
        "evidence_artifacts",
        sa.Column("source_system", sa.String(), nullable=False),
        sa.Column("source_url", sa.String(), nullable=False),
        sa.Column("s3_raw_key", sa.String(), nullable=False),
        sa.Column(
            "license_tier",
            sa.Enum(
                "PUBLIC_DOMAIN_US_GOV",
                "PUBLIC_FACTUAL_CLEAN",
                "BRAND_CONTRIBUTED_COMMERCIAL",
                "ODBL_SHARE_ALIKE_ISOLATED",
                name="licensetier",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("raw_excerpt_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("checksum", sa.String(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint(
            "license_tier <> 'ODBL_SHARE_ALIKE_ISOLATED'", name="ck_evidence_clean_license"
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="canonical_core",
    )
    op.create_table(
        "ingredient_nodes",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("linked_fdc_generic_id", sa.BigInteger(), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema="canonical_core",
    )
    op.create_table(
        "review_decisions",
        sa.Column("entity_type", sa.String(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("reviewer_id", sa.String(), nullable=False),
        sa.Column("reviewer_role", sa.String(), nullable=False),
        sa.Column(
            "decision_status",
            sa.Enum(
                "approved",
                "rejected",
                "needs_review",
                name="reviewstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="canonical_core",
    )
    op.create_index(
        "ix_review_entity",
        "review_decisions",
        ["entity_type", "entity_id"],
        unique=False,
        schema="canonical_core",
    )
    op.create_table(
        "off_products",
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("source_url", sa.String(), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "license_tier",
            sa.Enum(
                "PUBLIC_DOMAIN_US_GOV",
                "PUBLIC_FACTUAL_CLEAN",
                "BRAND_CONTRIBUTED_COMMERCIAL",
                "ODBL_SHARE_ALIKE_ISOLATED",
                name="licensetier",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint("license_tier = 'ODBL_SHARE_ALIKE_ISOLATED'", name="ck_off_only"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
        schema="odbl_isolated",
    )
    op.create_table(
        "api_usage_events",
        sa.Column("api_key_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("route", sa.String(), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("units", sa.Integer(), server_default="1", nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint(
            "units >= 0 AND status_code BETWEEN 100 AND 599", name="ck_usage_measure"
        ),
        sa.ForeignKeyConstraint(
            ["api_key_id"],
            ["canonical_core.api_keys.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
        schema="canonical_core",
    )
    op.create_index(
        "ix_usage_key_time",
        "api_usage_events",
        ["api_key_id", "occurred_at"],
        unique=False,
        schema="canonical_core",
    )
    op.create_table(
        "canonical_products",
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column(
            "item_domain",
            sa.Enum(
                "food",
                "beverage",
                "supplement",
                "non_food_disposable",
                "non_food_chemical",
                "non_food_equipment",
                name="itemdomain",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("canonical_name", sa.String(), nullable=False),
        sa.Column("short_description", sa.String(), nullable=True),
        sa.Column("brand_id", sa.Uuid(), nullable=True),
        sa.Column(
            "category_path", postgresql.ARRAY(sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("gpc_code", sa.String(), nullable=True),
        sa.Column("is_retail", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_foodservice", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("status", sa.String(), server_default="draft", nullable=False),
        sa.Column(
            "search_tsv",
            postgresql.TSVECTOR(),
            sa.Computed(
                "to_tsvector('english'::regconfig, canonical_name || ' ' || coalesce(short_description, ''))",
                persisted=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["brand_id"],
            ["canonical_core.brands.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
        schema="canonical_core",
    )
    op.create_index(
        op.f("ix_canonical_core_canonical_products_brand_id"),
        "canonical_products",
        ["brand_id"],
        unique=False,
        schema="canonical_core",
    )
    op.create_index(
        "ix_product_description_trgm",
        "canonical_products",
        ["short_description"],
        unique=False,
        schema="canonical_core",
        postgresql_using="gin",
        postgresql_ops={"short_description": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_product_name_trgm",
        "canonical_products",
        ["canonical_name"],
        unique=False,
        schema="canonical_core",
        postgresql_using="gin",
        postgresql_ops={"canonical_name": "gin_trgm_ops"},
    )
    op.create_index(
        "ix_product_search",
        "canonical_products",
        ["search_tsv"],
        unique=False,
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.create_table(
        "recall_events",
        sa.Column("recall_number", sa.String(), nullable=False),
        sa.Column("classification", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("reason_for_recall", sa.String(), nullable=True),
        sa.Column("report_date", sa.Date(), nullable=True),
        sa.Column("raw_record", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["canonical_core.evidence_artifacts.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("recall_number"),
        schema="canonical_core",
    )
    op.create_table(
        "price_estimates",
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column(
            "channel",
            sa.Enum(
                "retail",
                "foodservice_broadline",
                name="channel",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "pricing_uom",
            sa.Enum("CS", "EA", "LB", name="pricinguom", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("region_code", sa.String(), nullable=False),
        sa.Column("price_low", sa.Numeric(), nullable=False),
        sa.Column("price_mid", sa.Numeric(), nullable=False),
        sa.Column("price_high", sa.Numeric(), nullable=False),
        sa.Column("normalized_unit_price_mid", sa.Numeric(), nullable=False),
        sa.Column("normalized_uom", sa.String(), nullable=False),
        sa.Column("confidence_score", sa.Numeric(), nullable=False),
        sa.Column("methodology_version", sa.String(), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("drivers_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint("confidence_score BETWEEN 0 AND 1", name="ck_estimate_confidence"),
        sa.CheckConstraint(
            "price_low >= 0 AND price_mid >= price_low AND price_high >= price_mid AND normalized_unit_price_mid >= 0",
            name="ck_estimate_range",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["canonical_core.canonical_products.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="canonical_core",
    )
    op.create_index(
        "ix_estimate_product_channel_date",
        "price_estimates",
        ["product_id", "channel", "as_of_date"],
        unique=False,
        schema="canonical_core",
    )
    op.create_table(
        "product_formulations",
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("version_num", sa.Integer(), nullable=False),
        sa.Column(
            "effective_from",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_current", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("ingredient_statement_raw", sa.String(), nullable=True),
        sa.Column("nutrition_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("storage_profile_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "packaging_hierarchy_jsonb", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "license_tier",
            sa.Enum(
                "PUBLIC_DOMAIN_US_GOV",
                "PUBLIC_FACTUAL_CLEAN",
                "BRAND_CONTRIBUTED_COMMERCIAL",
                "ODBL_SHARE_ALIKE_ISOLATED",
                name="licensetier",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("content_hash", sa.String(), nullable=False),
        sa.Column(
            "anomaly_flags", postgresql.ARRAY(sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint(
            "jsonb_typeof(nutrition_jsonb) = 'object' AND nutrition_jsonb ?& ARRAY['per_serving', 'per_100g', 'anomaly_flags'] AND jsonb_typeof(nutrition_jsonb->'per_serving') = 'object' AND jsonb_typeof(nutrition_jsonb->'per_100g') = 'object' AND jsonb_typeof(nutrition_jsonb->'anomaly_flags') = 'array'",
            name="ck_nutrition_profile",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(storage_profile_jsonb) = 'object'", name="ck_storage_profile"
        ),
        sa.CheckConstraint(
            "jsonb_typeof(packaging_hierarchy_jsonb) = 'object'", name="ck_packaging_profile"
        ),
        sa.CheckConstraint(
            "license_tier <> 'ODBL_SHARE_ALIKE_ISOLATED'", name="ck_formulation_clean_license"
        ),
        sa.CheckConstraint(
            "(is_current AND effective_to IS NULL) OR (NOT is_current AND effective_to >= effective_from AND effective_to IS NOT NULL)",
            name="ck_formulation_interval",
        ),
        sa.CheckConstraint("version_num > 0", name="ck_version_positive"),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["canonical_core.canonical_products.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "version_num"),
        schema="canonical_core",
    )
    op.create_index(
        "ix_formulation_nutrition_jsonb",
        "product_formulations",
        ["nutrition_jsonb"],
        unique=False,
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.create_index(
        "ix_formulation_packaging_hierarchy_jsonb",
        "product_formulations",
        ["packaging_hierarchy_jsonb"],
        unique=False,
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.create_index(
        "ix_formulation_storage_profile_jsonb",
        "product_formulations",
        ["storage_profile_jsonb"],
        unique=False,
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.create_index(
        "ux_current_formulation",
        "product_formulations",
        ["product_id"],
        unique=True,
        schema="canonical_core",
        postgresql_where=sa.text("is_current"),
    )
    op.create_table(
        "product_identifiers",
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column(
            "identifier_type",
            sa.Enum(
                "GTIN_14",
                "GTIN_12_UPC",
                "MFR_ITEM_NUM",
                "USDA_FDC_ID",
                "USDA_CN_NUM",
                name="identifiertype",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("identifier_value", sa.String(), nullable=False),
        sa.Column("namespace", sa.String(), nullable=False),
        sa.Column("confidence", sa.Numeric(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint(
            "(identifier_type <> 'GTIN_14' OR identifier_value ~ '^[0-9]{14}$') AND (identifier_type <> 'GTIN_12_UPC' OR identifier_value ~ '^[0-9]{12}$')",
            name="ck_gtin_length",
        ),
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_identifier_confidence"),
        sa.CheckConstraint(
            "length(btrim(identifier_value)) > 0 AND length(btrim(namespace)) > 0",
            name="ck_identifier_present",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["canonical_core.canonical_products.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("identifier_type", "identifier_value", "namespace"),
        schema="canonical_core",
    )
    op.create_index(
        op.f("ix_canonical_core_product_identifiers_product_id"),
        "product_identifiers",
        ["product_id"],
        unique=False,
        schema="canonical_core",
    )
    op.create_table(
        "recall_products",
        sa.Column("recall_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["canonical_core.canonical_products.id"],
        ),
        sa.ForeignKeyConstraint(
            ["recall_id"],
            ["canonical_core.recall_events.id"],
        ),
        sa.PrimaryKeyConstraint("recall_id", "product_id"),
        schema="canonical_core",
    )
    op.create_index(
        op.f("ix_canonical_core_recall_products_product_id"),
        "recall_products",
        ["product_id"],
        unique=False,
        schema="canonical_core",
    )
    op.create_table(
        "allergen_assessments",
        sa.Column("formulation_id", sa.Uuid(), nullable=False),
        sa.Column(
            "allergen_code",
            sa.Enum(
                "milk",
                "eggs",
                "fish",
                "crustacean_shellfish",
                "tree_nuts",
                "peanuts",
                "wheat",
                "soybeans",
                "sesame",
                "gluten",
                "sulfites",
                "mustard",
                "celery",
                "lupin",
                "molluscs",
                name="allergencode",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "state",
            sa.Enum(
                "CONTAINS",
                "MAY_CONTAIN_SHARED_EQUIPMENT",
                "MAY_CONTAIN_SHARED_FACILITY",
                "NOT_INTENTIONALLY_INCLUDED",
                "VERIFIED_FREE_FROM",
                "UNKNOWN",
                name="allergenstate",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("source_code_raw", sa.String(), nullable=True),
        sa.Column("confidence_score", sa.Numeric(), nullable=False),
        sa.Column(
            "verification_tier",
            sa.Enum(
                "source_reported",
                "verified",
                name="verificationtier",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint(
            "CASE upper(regexp_replace(coalesce(source_code_raw, ''), '^[[:space:]]+|[[:space:]]+$', '', 'g'))\n            WHEN 'C' THEN state = 'CONTAINS'\n            WHEN 'CONTAINS' THEN state = 'CONTAINS'\n            WHEN 'NII' THEN state = 'NOT_INTENTIONALLY_INCLUDED'\n            WHEN 'NOT INTENTIONALLY INCLUDED' THEN state = 'NOT_INTENTIONALLY_INCLUDED'\n            WHEN 'NOT_INTENTIONALLY_INCLUDED' THEN state = 'NOT_INTENTIONALLY_INCLUDED'\n            WHEN 'NK' THEN state = 'UNKNOWN'\n            WHEN 'NOT KNOWN' THEN state = 'UNKNOWN'\n            WHEN 'UNKNOWN' THEN state = 'UNKNOWN'\n            WHEN '' THEN state = 'UNKNOWN'\n            ELSE true END",
            name="ck_allergen_source_mapping",
        ),
        sa.CheckConstraint(
            "state <> 'VERIFIED_FREE_FROM' OR verification_tier = 'verified'",
            name="ck_free_from_verification",
        ),
        sa.CheckConstraint("confidence_score BETWEEN 0 AND 1", name="ck_allergen_confidence"),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["canonical_core.evidence_artifacts.id"],
        ),
        sa.ForeignKeyConstraint(
            ["formulation_id"],
            ["canonical_core.product_formulations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("formulation_id", "allergen_code"),
        schema="canonical_core",
    )
    op.create_index(
        op.f("ix_canonical_core_allergen_assessments_evidence_id"),
        "allergen_assessments",
        ["evidence_id"],
        unique=False,
        schema="canonical_core",
    )
    op.create_table(
        "formulation_ingredient_edges",
        sa.Column("formulation_id", sa.Uuid(), nullable=False),
        sa.Column("parent_node_id", sa.Uuid(), nullable=True),
        sa.Column("child_node_id", sa.Uuid(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("depth", sa.Integer(), nullable=False),
        sa.Column("estimated_pct_min", sa.Numeric(), nullable=True),
        sa.Column("estimated_pct_max", sa.Numeric(), nullable=True),
        sa.Column("is_sub_ingredient", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.CheckConstraint(
            "estimated_pct_min BETWEEN 0 AND 100 AND estimated_pct_max BETWEEN 0 AND 100 AND estimated_pct_min <= estimated_pct_max",
            name="ck_edge_percent",
        ),
        sa.CheckConstraint(
            "order_index >= 0 AND ((parent_node_id IS NULL AND depth = 0 AND NOT is_sub_ingredient) OR (parent_node_id IS NOT NULL AND depth > 0 AND is_sub_ingredient))",
            name="ck_edge_level",
        ),
        sa.CheckConstraint("parent_node_id IS DISTINCT FROM child_node_id", name="ck_edge_no_self"),
        sa.ForeignKeyConstraint(
            ["child_node_id"],
            ["canonical_core.ingredient_nodes.id"],
        ),
        sa.ForeignKeyConstraint(
            ["formulation_id"],
            ["canonical_core.product_formulations.id"],
        ),
        sa.ForeignKeyConstraint(
            ["parent_node_id"],
            ["canonical_core.ingredient_nodes.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "formulation_id", "parent_node_id", "child_node_id", postgresql_nulls_not_distinct=True
        ),
        sa.UniqueConstraint(
            "formulation_id", "parent_node_id", "order_index", postgresql_nulls_not_distinct=True
        ),
        schema="canonical_core",
    )
    op.create_index(
        "ix_edge_child",
        "formulation_ingredient_edges",
        ["formulation_id", "child_node_id"],
        unique=False,
        schema="canonical_core",
    )

    op.execute("""
        CREATE FUNCTION canonical_core.reject_rewrite() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = '23514';
        END $$""")
    for table in (
        "evidence_artifacts",
        "formulation_ingredient_edges",
        "allergen_assessments",
        "ingredient_nodes",
    ):
        op.execute(f"""CREATE TRIGGER reject_rewrite BEFORE UPDATE OR DELETE OR TRUNCATE
            ON canonical_core.{table} FOR EACH STATEMENT
            EXECUTE FUNCTION canonical_core.reject_rewrite()""")
    op.execute("""CREATE TRIGGER reject_remove BEFORE DELETE OR TRUNCATE
        ON canonical_core.product_formulations FOR EACH STATEMENT
        EXECUTE FUNCTION canonical_core.reject_rewrite()""")
    op.execute("""
        CREATE FUNCTION canonical_core.guard_version() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW IS NOT DISTINCT FROM OLD THEN RETURN NEW; END IF;
            IF NOT OLD.is_current OR NEW.is_current OR
                (to_jsonb(OLD) - 'is_current' - 'effective_to') IS DISTINCT FROM
                (to_jsonb(NEW) - 'is_current' - 'effective_to') THEN
                RAISE EXCEPTION 'insert a new formulation version' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER guard_version BEFORE UPDATE ON canonical_core.product_formulations
        FOR EACH ROW EXECUTE FUNCTION canonical_core.guard_version()""")
    op.execute("""
        CREATE FUNCTION canonical_core.guard_edge() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            -- Serialize writers for this graph. A row-version change also forces a stale
            -- repeatable-read writer to retry instead of inspecting an old graph snapshot.
            UPDATE canonical_core.product_formulations SET is_current = is_current
              WHERE id = NEW.formulation_id AND is_current;
            IF NOT FOUND THEN
                RAISE EXCEPTION 'requires a current formulation' USING ERRCODE = '23514';
            END IF;
            IF NEW.parent_node_id IS NULL THEN RETURN NEW; END IF;
            IF NOT EXISTS (SELECT 1 FROM canonical_core.formulation_ingredient_edges
                WHERE formulation_id = NEW.formulation_id AND child_node_id = NEW.parent_node_id
                  AND depth = NEW.depth - 1) THEN
                RAISE EXCEPTION 'insert parent at preceding depth first' USING ERRCODE = '23514';
            END IF;
            IF EXISTS (
                WITH RECURSIVE reachable(id) AS (
                    SELECT NEW.child_node_id
                    UNION
                    SELECT e.child_node_id FROM reachable r
                    JOIN canonical_core.formulation_ingredient_edges e ON e.parent_node_id = r.id
                    WHERE e.formulation_id = NEW.formulation_id
                ) SELECT 1 FROM reachable WHERE id = NEW.parent_node_id
            ) THEN
                RAISE EXCEPTION 'ingredient cycle' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END $$""")
    op.execute("""CREATE TRIGGER guard_edge BEFORE INSERT ON canonical_core.formulation_ingredient_edges
        FOR EACH ROW EXECUTE FUNCTION canonical_core.guard_edge()""")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        "ix_edge_child", table_name="formulation_ingredient_edges", schema="canonical_core"
    )
    op.drop_table("formulation_ingredient_edges", schema="canonical_core")
    op.drop_index(
        op.f("ix_canonical_core_allergen_assessments_evidence_id"),
        table_name="allergen_assessments",
        schema="canonical_core",
    )
    op.drop_table("allergen_assessments", schema="canonical_core")
    op.drop_index(
        op.f("ix_canonical_core_recall_products_product_id"),
        table_name="recall_products",
        schema="canonical_core",
    )
    op.drop_table("recall_products", schema="canonical_core")
    op.drop_index(
        op.f("ix_canonical_core_product_identifiers_product_id"),
        table_name="product_identifiers",
        schema="canonical_core",
    )
    op.drop_table("product_identifiers", schema="canonical_core")
    op.drop_index(
        "ux_current_formulation",
        table_name="product_formulations",
        schema="canonical_core",
        postgresql_where=sa.text("is_current"),
    )
    op.drop_index(
        "ix_formulation_storage_profile_jsonb",
        table_name="product_formulations",
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.drop_index(
        "ix_formulation_packaging_hierarchy_jsonb",
        table_name="product_formulations",
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.drop_index(
        "ix_formulation_nutrition_jsonb",
        table_name="product_formulations",
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.drop_table("product_formulations", schema="canonical_core")
    op.drop_index(
        "ix_estimate_product_channel_date", table_name="price_estimates", schema="canonical_core"
    )
    op.drop_table("price_estimates", schema="canonical_core")
    op.drop_table("recall_events", schema="canonical_core")
    op.drop_index(
        "ix_product_search",
        table_name="canonical_products",
        schema="canonical_core",
        postgresql_using="gin",
    )
    op.drop_index(
        "ix_product_name_trgm",
        table_name="canonical_products",
        schema="canonical_core",
        postgresql_using="gin",
        postgresql_ops={"canonical_name": "gin_trgm_ops"},
    )
    op.drop_index(
        "ix_product_description_trgm",
        table_name="canonical_products",
        schema="canonical_core",
        postgresql_using="gin",
        postgresql_ops={"short_description": "gin_trgm_ops"},
    )
    op.drop_index(
        op.f("ix_canonical_core_canonical_products_brand_id"),
        table_name="canonical_products",
        schema="canonical_core",
    )
    op.drop_table("canonical_products", schema="canonical_core")
    op.drop_index("ix_usage_key_time", table_name="api_usage_events", schema="canonical_core")
    op.drop_table("api_usage_events", schema="canonical_core")
    op.drop_table("off_products", schema="odbl_isolated")
    op.drop_index("ix_review_entity", table_name="review_decisions", schema="canonical_core")
    op.drop_table("review_decisions", schema="canonical_core")
    op.drop_table("ingredient_nodes", schema="canonical_core")
    op.drop_table("evidence_artifacts", schema="canonical_core")
    op.drop_table("brands", schema="canonical_core")
    op.drop_index(
        op.f("ix_canonical_core_api_keys_prefix"), table_name="api_keys", schema="canonical_core"
    )
    op.drop_table("api_keys", schema="canonical_core")

    op.execute("DROP FUNCTION canonical_core.guard_edge()")
    op.execute("DROP FUNCTION canonical_core.guard_version()")
    op.execute("DROP FUNCTION canonical_core.reject_rewrite()")
    op.execute("DROP SCHEMA odbl_isolated")
    op.execute("DROP SCHEMA canonical_core")
    # Extensions are database-wide and may have been provisioned by RDS or Compose.
