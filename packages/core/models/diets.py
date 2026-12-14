from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import CORE, Base, Created, JSONDict, fk


class DietSource:
    license_tier: Mapped[str] = mapped_column(sa.String(40))
    evidence_artifact_id: Mapped[UUID] = mapped_column(fk("evidence_artifacts"))


CANONICAL_LICENSE = (
    "license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN',"
    "'BRAND_CONTRIBUTED_COMMERCIAL','FIRST_PARTY_CANONICAL')"
)


class DietAuthorityProfile(DietSource, Created, Base):
    __tablename__ = "diet_authority_profiles"
    __table_args__ = (
        sa.CheckConstraint(CANONICAL_LICENSE),
        sa.CheckConstraint("pedigree_tier in ('KF-A','KF-B','KF-S','KF-U')"),
        {"schema": CORE},
    )
    profile_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(sa.String(48), unique=True)
    issuing_body: Mapped[str] = mapped_column(sa.Text)
    document_title: Mapped[str] = mapped_column(sa.Text)
    publication_year: Mapped[int] = mapped_column(sa.SmallInteger)
    pedigree_tier: Mapped[str] = mapped_column(sa.String(8))


class DietProtocol(DietSource, Created, Base):
    __tablename__ = "diet_protocols"
    __table_args__ = (
        sa.CheckConstraint(CANONICAL_LICENSE),
        sa.CheckConstraint(
            "category in ('GLP1','CLINICAL','MTM','IDDSI','DRUG','RELIGIOUS','LIFESTAGE','PERFORMANCE','LIFESTYLE')"
        ),
        sa.CheckConstraint("precedence_tier BETWEEN 1 AND 6"),
        sa.CheckConstraint("evidence_pedigree in ('KF-A','KF-B','KF-S','KF-U')"),
        {"schema": CORE},
    )
    protocol_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    kdp_code: Mapped[str] = mapped_column(sa.String(24), unique=True)
    slug: Mapped[str] = mapped_column(sa.String(80), unique=True)
    display_name: Mapped[str] = mapped_column(sa.Text)
    category: Mapped[str] = mapped_column(sa.String(32))
    precedence_tier: Mapped[int] = mapped_column(sa.SmallInteger)
    evidence_pedigree: Mapped[str] = mapped_column(sa.String(8))
    default_authority_profile_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(f"{CORE}.diet_authority_profiles.profile_id")
    )
    requires_rd_supervision: Mapped[bool] = mapped_column(server_default=sa.false())
    is_modifier: Mapped[bool] = mapped_column(server_default=sa.false())
    fhir_snomed_code: Mapped[str | None] = mapped_column(sa.String(32))
    icd10_codes: Mapped[list[str]] = mapped_column(ARRAY(sa.Text), server_default="{}")
    hcpcs_cpt_codes: Mapped[list[str]] = mapped_column(ARRAY(sa.Text), server_default="{}")
    nutrient_gap_alerts_jsonb: Mapped[list[Any]] = mapped_column(JSONB, server_default="[]")
    contraindications_jsonb: Mapped[list[Any]] = mapped_column(JSONB, server_default="[]")
    metadata_jsonb: Mapped[JSONDict] = mapped_column(JSONB, server_default="{}")
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class DietNutrientBound(DietSource, Base):
    __tablename__ = "diet_nutrient_bounds"
    __table_args__ = (
        sa.CheckConstraint(CANONICAL_LICENSE),
        sa.CheckConstraint(
            "scope in ('PER_DAY','PER_MEAL','PER_100KCAL','PER_KG_RBW','PER_SERVING','DAILY_VARIANCE_PCT')"
        ),
        sa.CheckConstraint("greatest(min_val,hard_floor) <= least(max_val,hard_ceiling)"),
        sa.Index(
            "ix_diet_bound_lookup", "protocol_id", "authority_profile_id", "nutrient_key", "scope"
        ),
        {"schema": CORE},
    )
    bound_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    protocol_id: Mapped[UUID] = mapped_column(sa.ForeignKey(f"{CORE}.diet_protocols.protocol_id"))
    authority_profile_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(f"{CORE}.diet_authority_profiles.profile_id")
    )
    nutrient_key: Mapped[str] = mapped_column(sa.String(64))
    scope: Mapped[str] = mapped_column(sa.String(24))
    min_val: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    target_val: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    max_val: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    hard_ceiling: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    hard_floor: Mapped[Decimal | None] = mapped_column(sa.Numeric)
    is_individualized_by_labs: Mapped[bool] = mapped_column(server_default=sa.false())
    unit: Mapped[str] = mapped_column(sa.String(24))
    notes: Mapped[str | None] = mapped_column(sa.Text)


class DietIngredientRule(DietSource, Base):
    __tablename__ = "diet_ingredient_rules"
    __table_args__ = (
        sa.CheckConstraint(CANONICAL_LICENSE),
        sa.CheckConstraint(
            "target_type in ('FOODON_CLASS','ADDITIVE_FLAG','COMPOUND','ALLERGEN_KAS','ANIMAL_ORIGIN','UPF_TIER','FOOD_GROUP','KEYWORD_TOKEN')"
        ),
        sa.CheckConstraint("action in ('EXCLUDE','REQUIRE','LIMIT_SERVING','PAIR_WITH','WARN')"),
        sa.CheckConstraint("severity in ('CRITICAL','MAJOR','MODERATE','ADVISORY')"),
        sa.Index("ix_diet_ingredient_lookup", "protocol_id", "target_type", "target_identifier"),
        {"schema": CORE},
    )
    rule_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    protocol_id: Mapped[UUID] = mapped_column(sa.ForeignKey(f"{CORE}.diet_protocols.protocol_id"))
    authority_profile_id: Mapped[UUID | None] = mapped_column(
        sa.ForeignKey(f"{CORE}.diet_authority_profiles.profile_id")
    )
    target_type: Mapped[str] = mapped_column(sa.String(32))
    target_identifier: Mapped[str] = mapped_column(sa.String(128))
    action: Mapped[str] = mapped_column(sa.String(24))
    threshold_jsonb: Mapped[JSONDict | None] = mapped_column(JSONB)
    fail_closed_on_unknown: Mapped[bool] = mapped_column(server_default=sa.true())
    severity: Mapped[str] = mapped_column(sa.String(16))
    rationale: Mapped[str] = mapped_column(sa.Text)


class DietProcessRule(DietSource, Base):
    __tablename__ = "diet_process_rules"
    __table_args__ = (
        sa.CheckConstraint(CANONICAL_LICENSE),
        sa.CheckConstraint(
            "rule_type in ('BLOCK_UO','REQUIRE_UO','TEXTURE_IDDSI','TEMP_SERVING','HACCP_LOCK','EQUIPMENT_SEGREGATION','TEMPORAL_WINDOW','GEOMETRY_CHOKING')"
        ),
        sa.CheckConstraint("kitchen_mode in ('home','commercial','both')"),
        {"schema": CORE},
    )
    process_rule_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    protocol_id: Mapped[UUID] = mapped_column(sa.ForeignKey(f"{CORE}.diet_protocols.protocol_id"))
    rule_type: Mapped[str] = mapped_column(sa.String(32))
    uo_or_kps_ref: Mapped[str | None] = mapped_column(sa.String(32))
    parameters_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    kitchen_mode: Mapped[str] = mapped_column(sa.String(16), server_default="both")


class DietDrugInteraction(DietSource, Base):
    __tablename__ = "diet_drug_interactions"
    __table_args__ = (
        sa.CheckConstraint(CANONICAL_LICENSE),
        sa.CheckConstraint("clinical_severity in ('CONTRAINDICATED','MAJOR','MODERATE')"),
        {"schema": CORE},
    )
    interaction_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    protocol_id: Mapped[UUID] = mapped_column(sa.ForeignKey(f"{CORE}.diet_protocols.protocol_id"))
    drug_class_or_name: Mapped[str] = mapped_column(sa.String(128))
    rxnorm_code: Mapped[str | None] = mapped_column(sa.String(32))
    interaction_mechanism: Mapped[str] = mapped_column(sa.String(48))
    rule_payload_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    clinical_severity: Mapped[str] = mapped_column(sa.String(16))


class DietConflictResolution(DietSource, Base):
    __tablename__ = "diet_conflict_resolutions"
    __table_args__ = (
        sa.CheckConstraint(CANONICAL_LICENSE),
        sa.CheckConstraint(
            "conflict_type in ('HARD_INFEASIBILITY','SOFT_TENSION','PRECEDENCE_OVERRIDE')"
        ),
        sa.CheckConstraint("protocol_a_slug <> protocol_b_slug"),
        sa.CheckConstraint("winning_protocol_slug IN (protocol_a_slug,protocol_b_slug)"),
        {"schema": CORE},
    )
    resolution_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    conflict_code: Mapped[str] = mapped_column(sa.String(64), unique=True)
    protocol_a_slug: Mapped[str] = mapped_column(
        sa.String(80), sa.ForeignKey(f"{CORE}.diet_protocols.slug")
    )
    protocol_b_slug: Mapped[str] = mapped_column(
        sa.String(80), sa.ForeignKey(f"{CORE}.diet_protocols.slug")
    )
    conflict_type: Mapped[str] = mapped_column(sa.String(24))
    winning_protocol_slug: Mapped[str | None] = mapped_column(
        sa.String(80), sa.ForeignKey(f"{CORE}.diet_protocols.slug")
    )
    resolved_bounds_override_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    culinary_mitigation_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    requires_rd_escalation: Mapped[bool] = mapped_column(server_default=sa.true())
    clinical_rationale: Mapped[str] = mapped_column(sa.Text)


class ProductDietEvaluation(Base):
    __tablename__ = "product_diet_evaluations"
    __table_args__ = (
        sa.CheckConstraint(
            "compatibility_status in ('COMPLIANT','CONDITIONAL','NON_COMPLIANT','UNKNOWN')"
        ),
        sa.CheckConstraint("composite_score BETWEEN 0 AND 100"),
        sa.UniqueConstraint("formulation_id", "protocol_id", "authority_profile_id"),
        sa.Index(
            "ix_diet_evaluation_filter",
            "protocol_id",
            "compatibility_status",
            sa.text("composite_score DESC"),
        ),
        {"schema": CORE},
    )
    evaluation_id: Mapped[UUID] = mapped_column(
        primary_key=True, server_default=sa.text("gen_random_uuid()")
    )
    canonical_product_id: Mapped[UUID] = mapped_column(fk("canonical_products"))
    formulation_id: Mapped[UUID] = mapped_column(fk("product_formulations"))
    protocol_id: Mapped[UUID] = mapped_column(sa.ForeignKey(f"{CORE}.diet_protocols.protocol_id"))
    authority_profile_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(f"{CORE}.diet_authority_profiles.profile_id")
    )
    compatibility_status: Mapped[str] = mapped_column(sa.String(24))
    composite_score: Mapped[Decimal | None] = mapped_column(sa.Numeric(5, 2))
    subscores_jsonb: Mapped[JSONDict | None] = mapped_column(JSONB)
    blocking_reasons_jsonb: Mapped[list[Any]] = mapped_column(JSONB, server_default="[]")
    rule_version: Mapped[str] = mapped_column(sa.String(24), server_default="diet_v2.0")
    evaluated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
