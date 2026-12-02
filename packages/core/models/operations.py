from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from packages.core.enums import ApiTier, Channel, PricingUOM, ReviewStatus

from .base import CORE, Base, Created, Identity, JSONDict, choices, fk


class PriceEstimate(Identity, Base):
    __tablename__ = "price_estimates"
    __table_args__ = (
        sa.Index("ix_estimate_product_channel_date", "product_id", "channel", "as_of_date"),
        sa.CheckConstraint(
            "price_low >= 0 AND price_mid >= price_low AND price_high >= price_mid AND normalized_unit_price_mid >= 0",
            name="ck_estimate_range",
        ),
        sa.CheckConstraint("confidence_score BETWEEN 0 AND 1", name="ck_estimate_confidence"),
        {"schema": CORE},
    )
    product_id: Mapped[UUID] = mapped_column(fk("canonical_products"))
    channel: Mapped[Channel] = mapped_column(choices(Channel))
    pricing_uom: Mapped[PricingUOM] = mapped_column(choices(PricingUOM))
    region_code: Mapped[str]
    price_low: Mapped[Decimal] = mapped_column(sa.Numeric)
    price_mid: Mapped[Decimal] = mapped_column(sa.Numeric)
    price_high: Mapped[Decimal] = mapped_column(sa.Numeric)
    normalized_unit_price_mid: Mapped[Decimal] = mapped_column(sa.Numeric)
    normalized_uom: Mapped[str]
    confidence_score: Mapped[Decimal] = mapped_column(sa.Numeric)
    methodology_version: Mapped[str]
    as_of_date: Mapped[date]
    recorded_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    drivers_jsonb: Mapped[JSONDict] = mapped_column(JSONB)


class RecallEvent(Identity, Base):
    __tablename__ = "recall_events"
    __table_args__ = {"schema": CORE}
    # The existing unique column holds either an FDA number or a provisional source key.
    source_reference: Mapped[str] = mapped_column("recall_number", unique=True)
    classification: Mapped[str | None]
    status: Mapped[str | None]
    reason_for_recall: Mapped[str | None]
    report_date: Mapped[date | None]
    raw_record: Mapped[JSONDict] = mapped_column(JSONB)
    evidence_id: Mapped[UUID] = mapped_column(fk("evidence_artifacts"))

    @property
    def recall_number(self) -> str | None:
        number = self.raw_record.get("recall_number")
        if number is None and not self.source_reference.startswith("pending:"):
            number = self.source_reference
        return str(number or "").strip() or None

    @property
    def fda_event_id(self) -> str | None:
        value = self.raw_record.get("event_id")
        return str(value or "").strip() or None


class RecallProduct(Base):
    __tablename__ = "recall_products"
    __table_args__ = {"schema": CORE}
    recall_id: Mapped[UUID] = mapped_column(fk("recall_events"), primary_key=True)
    product_id: Mapped[UUID] = mapped_column(fk("canonical_products"), primary_key=True, index=True)


class ReviewDecision(Identity, Created, Base):
    __tablename__ = "review_decisions"
    __table_args__ = (sa.Index("ix_review_entity", "entity_type", "entity_id"), {"schema": CORE})
    entity_type: Mapped[str]
    entity_id: Mapped[UUID]
    reviewer_id: Mapped[str]
    reviewer_role: Mapped[str]
    decision_status: Mapped[ReviewStatus] = mapped_column(choices(ReviewStatus))
    notes: Mapped[str | None]
    previous_formulation_id: Mapped[UUID | None] = mapped_column(fk("product_formulations"))
    resulting_formulation_id: Mapped[UUID | None] = mapped_column(fk("product_formulations"))
    evidence_id: Mapped[UUID | None] = mapped_column(fk("evidence_artifacts"))
    changes_jsonb: Mapped[JSONDict | None] = mapped_column(JSONB)


class ApiKey(Identity, Created, Base):
    __tablename__ = "api_keys"
    __table_args__ = (
        sa.CheckConstraint("monthly_quota >= 0 AND rate_limit_rpm > 0", name="ck_key_limits"),
        sa.CheckConstraint("status IN ('active','revoked','suspended')", name="ck_key_status"),
        {"schema": CORE},
    )
    key_hash: Mapped[str] = mapped_column(unique=True)
    rd_reviewer_id: Mapped[str | None]
    prefix: Mapped[str] = mapped_column(index=True)
    tier: Mapped[ApiTier] = mapped_column(choices(ApiTier))
    monthly_quota: Mapped[int]
    rate_limit_rpm: Mapped[int]
    status: Mapped[str] = mapped_column(server_default="active")


class ApiUsageEvent(Identity, Base):
    __tablename__ = "api_usage_events"
    __table_args__ = (
        sa.Index("ix_usage_key_time", "api_key_id", "occurred_at"),
        sa.CheckConstraint(
            "units >= 0 AND status_code BETWEEN 100 AND 599", name="ck_usage_measure"
        ),
        {"schema": CORE},
    )
    api_key_id: Mapped[UUID] = mapped_column(fk("api_keys"))
    request_id: Mapped[UUID] = mapped_column(unique=True)
    occurred_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    route: Mapped[str]
    status_code: Mapped[int]
    units: Mapped[int] = mapped_column(server_default="1")
