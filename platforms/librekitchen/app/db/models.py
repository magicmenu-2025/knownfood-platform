from datetime import date, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CHAR,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

Json = dict[str, Any]


class Base(DeclarativeBase):
    pass


class ApiKey(Base):
    __tablename__ = "api_keys"
    __table_args__ = (
        CheckConstraint(
            "tier IN ('SANDBOX', 'MISSION_GRANT', 'CREDIT_PACK', 'STARTER', 'GROWTH', "
            "'SCALE', 'ENTERPRISE')",
            name="api_keys_tier_valid",
        ),
        CheckConstraint(
            "monthly_credit_quota >= 0 AND (daily_credit_quota IS NULL OR daily_credit_quota >= 0)"
            " AND rpm_limit > 0 AND credits_used_month >= 0 AND credits_used_today >= 0"
            " AND prepaid_credit_balance >= 0 AND telemetry_event_counter >= 0",
            name="api_keys_usage_valid",
        ),
        CheckConstraint(
            "usage_month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'", name="api_keys_usage_month_valid"
        ),
        CheckConstraint(
            "(signer_role IS NULL) = (public_key_pem IS NULL)", name="api_keys_signer_pair"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    owner_name: Mapped[str] = mapped_column(String(200))
    tier: Mapped[str] = mapped_column(String(24))
    monthly_credit_quota: Mapped[int]
    daily_credit_quota: Mapped[int | None]
    rpm_limit: Mapped[int]
    credits_used_month: Mapped[int] = mapped_column(Integer, server_default="0")
    usage_month: Mapped[str] = mapped_column(CHAR(7))
    credits_used_today: Mapped[int] = mapped_column(Integer, server_default="0")
    usage_day: Mapped[date] = mapped_column(Date)
    prepaid_credit_balance: Mapped[int] = mapped_column(Integer, server_default="0")
    telemetry_event_counter: Mapped[int] = mapped_column(Integer, server_default="0")
    data_license: Mapped[str] = mapped_column(String(64))
    owner_email: Mapped[str | None] = mapped_column(String(254))
    # Retained for downgrade and for public verification on the previous Lambda version.
    _legacy_monthly_quota: Mapped[int | None] = mapped_column("monthly_quota")
    _legacy_requests_used: Mapped[int] = mapped_column("requests_used", server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    signer_role: Mapped[str | None] = mapped_column(String(80))
    public_key_pem: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ApiUsageEvent(Base):
    __tablename__ = "api_usage_events"
    __table_args__ = (Index("ix_api_usage_events_key_created", "api_key_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    api_key_id: Mapped[UUID | None] = mapped_column(ForeignKey("api_keys.id", ondelete="SET NULL"))
    route_key: Mapped[str] = mapped_column(String(128))
    method: Mapped[str] = mapped_column(String(16))
    status_code: Mapped[int] = mapped_column(SmallInteger)
    credits_charged: Mapped[int] = mapped_column(Integer, server_default="1")
    waiver_reason: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class AnonymousUsage(Base):
    __tablename__ = "anonymous_usage"
    __table_args__ = (
        CheckConstraint("requests_used > 0", name="anonymous_usage_positive"),
        Index("ix_anonymous_usage_month", "usage_month"),
    )

    ip_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    usage_month: Mapped[date] = mapped_column(Date, primary_key=True)
    requests_used: Mapped[int]


class RecipeDag(Base):
    __tablename__ = "recipe_dags"
    __table_args__ = (
        ForeignKeyConstraint(
            ["id", "current_revision_id"],
            ["dag_revisions.dag_id", "dag_revisions.id"],
            name="fk_dag_current_revision",
            use_alter=True,
        ),
        ForeignKeyConstraint(
            ["parent_dag_id", "fork_base_revision_id"],
            ["dag_revisions.dag_id", "dag_revisions.id"],
            name="fk_dag_fork_base",
            use_alter=True,
        ),
        CheckConstraint(
            "(parent_dag_id IS NULL) = (fork_base_revision_id IS NULL)", name="dag_fork_pair"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    canonical_uri: Mapped[str] = mapped_column(String(128), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    parent_dag_id: Mapped[UUID | None] = mapped_column(ForeignKey("recipe_dags.id"), index=True)
    fork_base_revision_id: Mapped[UUID | None] = mapped_column(Uuid)
    current_revision_id: Mapped[UUID | None] = mapped_column(Uuid)
    license: Mapped[str] = mapped_column(String(16), server_default="CC-BY-SA-4.0")
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("api_keys.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DagRevision(Base):
    __tablename__ = "dag_revisions"
    __table_args__ = (
        UniqueConstraint("dag_id", "semver", name="uq_dag_revision_semver"),
        UniqueConstraint("dag_id", "id", name="uq_dag_revision_dag_id"),
        CheckConstraint("base_servings > 0", name="dag_revision_servings_positive"),
        CheckConstraint("trust_tier BETWEEN 0 AND 3", name="dag_revision_trust_valid"),
        CheckConstraint(
            "rating_count >= 0 AND avg_rating BETWEEN 0 AND 5", name="dag_revision_rating_valid"
        ),
        Index("ix_dag_revisions_graph_gin", "graph_jsonb", postgresql_using="gin"),
        Index("ix_dag_revisions_allergens_gin", "rollup_allergens_jsonb", postgresql_using="gin"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    dag_id: Mapped[UUID] = mapped_column(ForeignKey("recipe_dags.id"))
    semver: Mapped[str] = mapped_column(String(100))
    content_hash_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    base_servings: Mapped[float]
    graph_jsonb: Mapped[Json] = mapped_column(JSONB)
    trust_tier: Mapped[int] = mapped_column(SmallInteger, server_default="0", index=True)
    lint_report_jsonb: Mapped[Json] = mapped_column(JSONB)
    rollup_nutrition_jsonb: Mapped[Json] = mapped_column(JSONB)
    rollup_allergens_jsonb: Mapped[Json] = mapped_column(JSONB)
    avg_rating: Mapped[float] = mapped_column(Float, server_default="0")
    rating_count: Mapped[int] = mapped_column(Integer, server_default="0")
    created_by: Mapped[UUID] = mapped_column(ForeignKey("api_keys.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DagPullRequest(Base):
    __tablename__ = "dag_pull_requests"
    __table_args__ = (
        CheckConstraint("status IN ('OPEN', 'MERGED', 'REJECTED')", name="dag_pr_status_valid"),
        Index("ix_dag_pull_requests_target_status", "target_dag_id", "status"),
        Index(
            "uq_dag_pull_requests_open_source",
            "target_dag_id",
            "source_revision_id",
            unique=True,
            postgresql_where=text("status = 'OPEN'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    target_dag_id: Mapped[UUID] = mapped_column(ForeignKey("recipe_dags.id"))
    source_revision_id: Mapped[UUID] = mapped_column(ForeignKey("dag_revisions.id"))
    target_base_revision_id: Mapped[UUID] = mapped_column(ForeignKey("dag_revisions.id"))
    merged_revision_id: Mapped[UUID | None] = mapped_column(ForeignKey("dag_revisions.id"))
    title: Mapped[str] = mapped_column(String(200))
    rationale: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(8), server_default="OPEN")
    diff_summary_jsonb: Mapped[Json] = mapped_column(JSONB)
    opened_by: Mapped[UUID] = mapped_column(ForeignKey("api_keys.id"))
    reviewer_id: Mapped[UUID | None] = mapped_column(ForeignKey("api_keys.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DagRating(Base):
    __tablename__ = "dag_ratings"
    __table_args__ = (
        UniqueConstraint("revision_id", "user_id", name="uq_dag_ratings_revision_user"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="dag_ratings_value_valid"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    revision_id: Mapped[UUID] = mapped_column(ForeignKey("dag_revisions.id"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("api_keys.id"))
    rating: Mapped[int] = mapped_column(SmallInteger)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TrustAttestation(Base):
    __tablename__ = "trust_attestations"
    __table_args__ = (
        UniqueConstraint("revision_id", "signer_id", "signature_b64", name="uq_attestation"),
        Index("ix_trust_attestations_signer_id", "signer_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    revision_id: Mapped[UUID] = mapped_column(ForeignKey("dag_revisions.id"))
    signer_id: Mapped[UUID] = mapped_column(ForeignKey("api_keys.id"))
    signer_role: Mapped[str] = mapped_column(String(80))
    public_key_pem: Mapped[str] = mapped_column(Text)
    signature_b64: Mapped[str] = mapped_column(String(88))
    scope_jsonb: Mapped[Json] = mapped_column(JSONB)
    signed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TelemetryProof(Base):
    __tablename__ = "telemetry_proofs"

    revision_id: Mapped[UUID] = mapped_column(ForeignKey("dag_revisions.id"), primary_key=True)
    run_graph_id: Mapped[UUID] = mapped_column(Uuid)
    assertion_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DietProtocol(Base):
    __tablename__ = "diet_protocols"
    __table_args__ = (
        CheckConstraint("trust_tier BETWEEN 0 AND 3", name="diet_tier_valid"),
        CheckConstraint(
            "track IN ('CLINICAL_REMEDIATION','PROACTIVE_FLOURISHING')", name="diet_track_valid"
        ),
        CheckConstraint(
            "track <> 'CLINICAL_REMEDIATION' OR (trust_tier = 3 AND "
            "jsonb_array_length(citations_jsonb) >= 1 AND jsonb_array_length(attestations_jsonb)"
            " >= 1)",
            name="diet_clinical_evidence",
        ),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    canonical_uri: Mapped[str] = mapped_column(Text, unique=True)
    semver: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(200))
    track: Mapped[str] = mapped_column(String(32))
    trust_tier: Mapped[int] = mapped_column(SmallInteger)
    evidence_grade: Mapped[str] = mapped_column(String(32))
    issuing_body: Mapped[str] = mapped_column(String(200))
    citations_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    attestations_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    rules_jsonb: Mapped[Json] = mapped_column(JSONB)
    fhir_mappings_jsonb: Mapped[Json] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FoodPersona(Base):
    __tablename__ = "food_personas"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    owner_subject_id: Mapped[UUID] = mapped_column(ForeignKey("api_keys.id"), index=True)
    display_name: Mapped[str] = mapped_column(String(200))
    safety_boundaries_jsonb: Mapped[Json] = mapped_column(JSONB)
    linked_diet_uris_jsonb: Mapped[list[str]] = mapped_column(JSONB)
    flourishing_goals_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    cultural_household_jsonb: Mapped[Json] = mapped_column(JSONB)
    fhir_nutrition_order_refs_jsonb: Mapped[list[str]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ScopedToken(Base):
    __tablename__ = "scoped_tokens"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    persona_id: Mapped[UUID] = mapped_column(ForeignKey("food_personas.id"), index=True)
    audience: Mapped[str] = mapped_column(String(128))
    compiled_constraints_jsonb: Mapped[Json] = mapped_column(JSONB)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KitchenTwin(Base):
    __tablename__ = "kitchen_twins"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("api_keys.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    kitchen_type: Mapped[str] = mapped_column(String(80))
    gln: Mapped[str] = mapped_column(String(13))
    geo_jsonb: Mapped[Json] = mapped_column(JSONB)
    zones_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    equipment_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    inventory_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RunGraph(Base):
    __tablename__ = "run_graphs"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    twin_id: Mapped[UUID] = mapped_column(ForeignKey("kitchen_twins.id"), index=True)
    status: Mapped[str] = mapped_column(String(20))
    source_orders_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    merged_graph_jsonb: Mapped[Json] = mapped_column(JSONB)
    sourcing_plan_jsonb: Mapped[Json] = mapped_column(JSONB)
    receiving_traceability_refs_jsonb: Mapped[list[Json]] = mapped_column(JSONB)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ReservationRequest(Base):
    __tablename__ = "reservation_requests"
    __table_args__ = (
        UniqueConstraint("twin_id", "reservation_ref"),
        CheckConstraint("pricing_model IN ('ZERO_GUEST_FEE','HYBRID_SPLIT','PREPAID_EXPERIENCE')"),
    )
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    twin_id: Mapped[UUID] = mapped_column(ForeignKey("kitchen_twins.id"))
    run_graph_id: Mapped[UUID] = mapped_column(ForeignKey("run_graphs.id"))
    reservation_ref: Mapped[str] = mapped_column(String(128))
    dag_revision_id: Mapped[UUID] = mapped_column(ForeignKey("dag_revisions.id"))
    scoped_token_id: Mapped[UUID] = mapped_column(ForeignKey("scoped_tokens.id"))
    party_size: Mapped[int]
    servings: Mapped[float]
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    pricing_model: Mapped[str] = mapped_column(String(32))
    guest_sourcing_surcharge_cents: Mapped[int]
    restaurant_fee_cents: Mapped[int]
    status: Mapped[str] = mapped_column(String(24))
    prep_card_jsonb: Mapped[Json] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TelemetrySample(Base):
    __tablename__ = "telemetry_events"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    twin_id: Mapped[UUID] = mapped_column(ForeignKey("kitchen_twins.id"))
    run_graph_id: Mapped[UUID] = mapped_column(ForeignKey("run_graphs.id"))
    run_node_id: Mapped[str] = mapped_column(String(128))
    sensor_id: Mapped[str] = mapped_column(String(128))
    sample_jsonb: Mapped[Json] = mapped_column(JSONB)
    __table_args__ = (
        Index("ix_telemetry_twin_run_time", twin_id, run_graph_id, ts.desc()),
        {"postgresql_partition_by": "RANGE (ts)"},
    )


class ComplianceAssertion(Base):
    __tablename__ = "compliance_assertions"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    run_graph_id: Mapped[UUID] = mapped_column(ForeignKey("run_graphs.id"), index=True)
    run_node_id: Mapped[str] = mapped_column(String(128))
    assertion_type: Mapped[str] = mapped_column(String(64))
    passed: Mapped[bool]
    evidence_window_jsonb: Mapped[Json] = mapped_column(JSONB)
    proof_hash_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
