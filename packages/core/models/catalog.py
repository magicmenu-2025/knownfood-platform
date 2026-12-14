from datetime import datetime
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from packages.core.enums import (
    AllergenCode,
    AllergenState,
    IdentifierType,
    ItemDomain,
    LicenseTier,
    VerificationTier,
)

from .base import CLEAN, CORE, OFF, Base, Created, Identity, JSONDict, choices, fk


class Brand(Identity, Base):
    __tablename__ = "brands"
    __table_args__ = ({"schema": CORE},)
    canonical_name: Mapped[str] = mapped_column(unique=True)
    normalized_aliases: Mapped[list[str]] = mapped_column(ARRAY(sa.Text), server_default="{}")


class CanonicalProduct(Identity, Created, Base):
    __tablename__ = "canonical_products"
    __table_args__ = (
        sa.Index(
            "ix_product_name_trgm",
            "canonical_name",
            postgresql_using="gin",
            postgresql_ops={"canonical_name": "gin_trgm_ops"},
        ),
        sa.Index(
            "ix_product_description_trgm",
            "short_description",
            postgresql_using="gin",
            postgresql_ops={"short_description": "gin_trgm_ops"},
        ),
        sa.Index(
            "ix_active_sitemap",
            "created_at",
            "id",
            postgresql_include=["slug", "updated_at"],
            postgresql_where=sa.text("status = 'active'"),
        ),
        sa.Index("ix_active_modified", "updated_at", postgresql_where=sa.text("status = 'active'")),
        sa.Index("ix_product_search", "search_tsv", postgresql_using="gin"),
        {"schema": CORE},
    )
    slug: Mapped[str] = mapped_column(unique=True)
    item_domain: Mapped[ItemDomain] = mapped_column(choices(ItemDomain))
    canonical_name: Mapped[str]
    short_description: Mapped[str | None]
    brand_id: Mapped[UUID | None] = mapped_column(fk("brands"), index=True)
    category_path: Mapped[list[str]] = mapped_column(ARRAY(sa.Text), server_default="{}")
    gpc_code: Mapped[str | None]
    is_retail: Mapped[bool] = mapped_column(server_default=sa.false())
    is_foodservice: Mapped[bool] = mapped_column(server_default=sa.false())
    status: Mapped[str] = mapped_column(server_default="draft")
    search_tsv: Mapped[str] = mapped_column(
        TSVECTOR,
        sa.Computed(
            "to_tsvector('english'::regconfig, canonical_name || ' ' || coalesce(short_description, ''))",
            persisted=True,
        ),
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()
    )


class ProductIdentifier(Identity, Base):
    __tablename__ = "product_identifiers"
    __table_args__ = (
        sa.UniqueConstraint("identifier_type", "identifier_value", "namespace"),
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_identifier_confidence"),
        sa.CheckConstraint(
            "length(btrim(identifier_value)) > 0 AND length(btrim(namespace)) > 0",
            name="ck_identifier_present",
        ),
        sa.CheckConstraint(
            "(identifier_type <> 'GTIN_14' OR identifier_value ~ '^[0-9]{14}$') AND (identifier_type <> 'GTIN_12_UPC' OR identifier_value ~ '^[0-9]{12}$')",
            name="ck_gtin_length",
        ),
        {"schema": CORE},
    )
    product_id: Mapped[UUID] = mapped_column(fk("canonical_products"), index=True)
    identifier_type: Mapped[IdentifierType] = mapped_column(choices(IdentifierType))
    identifier_value: Mapped[str]
    namespace: Mapped[str]
    confidence: Mapped[Decimal] = mapped_column(sa.Numeric)


class ProductFormulation(Identity, Base):
    __tablename__ = "product_formulations"
    __table_args__ = (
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
        sa.CheckConstraint(CLEAN, name="ck_formulation_clean_license"),
        sa.UniqueConstraint("product_id", "version_num"),
        sa.CheckConstraint("version_num > 0", name="ck_version_positive"),
        sa.CheckConstraint(
            "(is_current AND effective_to IS NULL) OR (NOT is_current AND effective_to >= effective_from AND effective_to IS NOT NULL)",
            name="ck_formulation_interval",
        ),
        sa.Index(
            "ux_current_formulation",
            "product_id",
            unique=True,
            postgresql_where=sa.text("is_current"),
        ),
        *(
            sa.Index(
                name, sa.text(f"((diet_additive_flags_jsonb->>'{key}')::{cast})"),
                postgresql_where=sa.text("is_current = true"),
            )
            for name, key, cast in (
                ("ix_current_diet_phosphate", "has_inorganic_phosphate_additive", "boolean"),
                ("ix_current_diet_kcl", "has_kcl_salt_substitute", "boolean"),
                ("ix_current_diet_glp1", "glp1_compatibility_score", "numeric"),
            )
        ),
        *(
            sa.Index("ix_formulation_" + col, col, postgresql_using="gin")
            for col in ("nutrition_jsonb", "packaging_hierarchy_jsonb", "storage_profile_jsonb")
        ),
        {"schema": CORE},
    )
    product_id: Mapped[UUID] = mapped_column(fk("canonical_products"))
    version_num: Mapped[int]
    effective_from: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    effective_to: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    is_current: Mapped[bool] = mapped_column(server_default=sa.true())
    diet_additive_flags_jsonb: Mapped[JSONDict | None] = mapped_column(JSONB(none_as_null=True))
    ingredient_statement_raw: Mapped[str | None]
    nutrition_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    storage_profile_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    packaging_hierarchy_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    license_tier: Mapped[LicenseTier] = mapped_column(choices(LicenseTier))
    source_evidence_id: Mapped[UUID | None] = mapped_column(fk("evidence_artifacts"))
    source_content_hash: Mapped[str | None]
    content_hash: Mapped[str]
    anomaly_flags: Mapped[list[str]] = mapped_column(ARRAY(sa.Text), server_default="{}")


class IngredientNode(Identity, Base):
    __tablename__ = "ingredient_nodes"
    __table_args__ = {"schema": CORE}
    name: Mapped[str]
    description: Mapped[str | None]
    diet_compounds_jsonb: Mapped[JSONDict | None] = mapped_column(JSONB(none_as_null=True))
    linked_fdc_generic_id: Mapped[int | None] = mapped_column(sa.BigInteger)


class FormulationIngredientEdge(Identity, Base):
    __tablename__ = "formulation_ingredient_edges"
    __table_args__ = (
        sa.UniqueConstraint(
            "formulation_id", "parent_node_id", "order_index", postgresql_nulls_not_distinct=True
        ),
        sa.UniqueConstraint(
            "formulation_id", "parent_node_id", "child_node_id", postgresql_nulls_not_distinct=True
        ),
        sa.Index("ix_edge_child", "formulation_id", "child_node_id"),
        sa.CheckConstraint("parent_node_id IS DISTINCT FROM child_node_id", name="ck_edge_no_self"),
        sa.CheckConstraint(
            "order_index >= 0 AND ((parent_node_id IS NULL AND depth = 0 AND NOT is_sub_ingredient) OR (parent_node_id IS NOT NULL AND depth > 0 AND is_sub_ingredient))",
            name="ck_edge_level",
        ),
        sa.CheckConstraint(
            "estimated_pct_min BETWEEN 0 AND 100 AND estimated_pct_max BETWEEN 0 AND 100 AND estimated_pct_min <= estimated_pct_max",
            name="ck_edge_percent",
        ),
        {"schema": CORE},
    )
    formulation_id: Mapped[UUID] = mapped_column(fk("product_formulations"))
    parent_node_id: Mapped[UUID | None] = mapped_column(fk("ingredient_nodes"))
    child_node_id: Mapped[UUID] = mapped_column(fk("ingredient_nodes"))
    order_index: Mapped[int]
    depth: Mapped[int]
    estimated_pct_min: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    estimated_pct_max: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    is_sub_ingredient: Mapped[bool]


class EvidenceArtifact(Identity, Base):
    __tablename__ = "evidence_artifacts"
    __table_args__ = (
        sa.CheckConstraint(CLEAN, name="ck_evidence_clean_license"),
        sa.Index("ix_evidence_replay", "checksum", sa.text("md5(raw_excerpt_jsonb::text)")),
        {"schema": CORE},
    )
    source_system: Mapped[str]
    source_url: Mapped[str]
    s3_raw_key: Mapped[str]
    license_tier: Mapped[LicenseTier] = mapped_column(choices(LicenseTier))
    retrieved_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    raw_excerpt_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    checksum: Mapped[str]


class AllergenAssessment(Identity, Base):
    __tablename__ = "allergen_assessments"
    __table_args__ = (
        sa.UniqueConstraint("formulation_id", "allergen_code"),
        sa.CheckConstraint("confidence_score BETWEEN 0 AND 1", name="ck_allergen_confidence"),
        sa.CheckConstraint(
            """CASE upper(regexp_replace(coalesce(source_code_raw, ''), '^[[:space:]]+|[[:space:]]+$', '', 'g'))
            WHEN 'C' THEN state = 'CONTAINS'
            WHEN 'CONTAINS' THEN state = 'CONTAINS'
            WHEN 'NII' THEN state = 'NOT_INTENTIONALLY_INCLUDED'
            WHEN 'NOT INTENTIONALLY INCLUDED' THEN state = 'NOT_INTENTIONALLY_INCLUDED'
            WHEN 'NOT_INTENTIONALLY_INCLUDED' THEN state = 'NOT_INTENTIONALLY_INCLUDED'
            WHEN 'NK' THEN state = 'UNKNOWN'
            WHEN 'NOT KNOWN' THEN state = 'UNKNOWN'
            WHEN 'UNKNOWN' THEN state = 'UNKNOWN'
            WHEN '' THEN state = 'UNKNOWN'
            ELSE true END""",
            name="ck_allergen_source_mapping",
        ),
        sa.CheckConstraint(
            "state <> 'VERIFIED_FREE_FROM' OR verification_tier IN ('verified', 'brand_attested', 'rd_reviewed')",
            name="ck_free_from_verification",
        ),
        {"schema": CORE},
    )
    formulation_id: Mapped[UUID] = mapped_column(fk("product_formulations"))
    allergen_code: Mapped[AllergenCode] = mapped_column(choices(AllergenCode))
    state: Mapped[AllergenState] = mapped_column(choices(AllergenState))
    source_code_raw: Mapped[str | None]
    confidence_score: Mapped[Decimal] = mapped_column(sa.Numeric)
    verification_tier: Mapped[VerificationTier] = mapped_column(choices(VerificationTier))
    evidence_id: Mapped[UUID] = mapped_column(fk("evidence_artifacts"), index=True)


class OffProduct(Identity, Base):
    __tablename__ = "off_products"
    __table_args__ = (
        sa.CheckConstraint("license_tier = 'ODBL_SHARE_ALIKE_ISOLATED'", name="ck_off_only"),
        {"schema": OFF},
    )
    code: Mapped[str] = mapped_column(unique=True)
    payload: Mapped[JSONDict] = mapped_column(JSONB)
    source_url: Mapped[str]
    retrieved_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    license_tier: Mapped[LicenseTier] = mapped_column(choices(LicenseTier))


class IngestCheckpoint(Base):
    __tablename__ = "ingest_checkpoints"
    __table_args__ = {"schema": CORE}
    source_url: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    checksum: Mapped[str] = mapped_column(sa.Text, primary_key=True)
    processed: Mapped[int] = mapped_column(sa.BigInteger)
