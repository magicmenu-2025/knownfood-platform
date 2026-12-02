from datetime import datetime
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import CORE, Base, Created, Identity, JSONDict


class SupplierOffer(Identity, Created, Base):
    __tablename__ = "supplier_offers"
    __table_args__ = (
        sa.Index("ix_supplier_offers_product_sku_uri", "product_sku_uri"),
        sa.Index("ix_supplier_offers_ingredient_concept_uri", "ingredient_concept_uri"),
        sa.CheckConstraint(
            "channel_type IN ('BROADLINE_WHOLESALE', 'LOCAL_PRODUCER_LOT', 'RETAIL_SINGLE_UNIT')",
            name="ck_supplier_offer_channel",
        ),
        sa.CheckConstraint("si_unit IN ('g', 'ml', 'each')", name="ck_supplier_offer_si_unit"),
        sa.CheckConstraint(
            "quantity_per_unit > 0 AND moq_units > 0 AND available_units >= 0 "
            "AND lead_time_minutes >= 0",
            name="ck_supplier_offer_pack_availability",
        ),
        sa.CheckConstraint(
            "unit_price_cents >= 0 AND normalized_price_per_si_unit_cents >= 0",
            name="ck_supplier_offer_prices",
        ),
        {"schema": CORE},
    )

    product_sku_uri: Mapped[str]
    ingredient_concept_uri: Mapped[str]
    seller_id: Mapped[str]
    fulfillment_carrier_id: Mapped[str]
    channel_type: Mapped[str]
    si_unit: Mapped[str]
    quantity_per_unit: Mapped[Decimal] = mapped_column(sa.Numeric)
    moq_units: Mapped[int] = mapped_column(sa.BigInteger)
    lead_time_minutes: Mapped[int] = mapped_column(sa.BigInteger)
    available_units: Mapped[int] = mapped_column(sa.BigInteger)
    available_from: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    available_until: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    unit_price_cents: Mapped[int] = mapped_column(sa.BigInteger)
    normalized_price_per_si_unit_cents: Mapped[Decimal] = mapped_column(sa.Numeric)
    allergen_states_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
    payload_jsonb: Mapped[JSONDict] = mapped_column(JSONB)


class TraceabilityEvent(Identity, Created, Base):
    __tablename__ = "traceability_events"
    __table_args__ = (
        sa.Index("ix_traceability_events_lot_time", "traceability_lot_code", "event_time"),
        sa.Index("ix_traceability_events_product_sku_uri", "product_sku_uri"),
        sa.Index("ix_traceability_events_event_time", "event_time"),
        sa.CheckConstraint(
            "event_type IN ('HARVESTING', 'COOLING', 'INITIAL_PACKING', "
            "'FIRST_LAND_BASED_RECEIVING', 'SHIPPING', 'RECEIVING', 'TRANSFORMATION')",
            name="ck_traceability_event_type",
        ),
        sa.CheckConstraint(
            "proof_hash_sha256 ~ '^[0-9a-f]{64}$'", name="ck_traceability_event_proof_hash"
        ),
        {"schema": CORE},
    )

    traceability_lot_code: Mapped[str]
    tlc_source_uri: Mapped[str]
    product_sku_uri: Mapped[str]
    event_type: Mapped[str]
    event_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    seller_id: Mapped[str]
    fulfillment_carrier_id: Mapped[str]
    proof_hash_sha256: Mapped[str]
    payload_jsonb: Mapped[JSONDict] = mapped_column(JSONB)
