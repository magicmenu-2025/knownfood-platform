"""Add supplier offers and append-only traceability events."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None
CORE = "canonical_core"


def upgrade() -> None:
    op.create_table(
        "supplier_offers",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("product_sku_uri", sa.String(), nullable=False),
        sa.Column("ingredient_concept_uri", sa.String(), nullable=False),
        sa.Column("seller_id", sa.String(), nullable=False),
        sa.Column("fulfillment_carrier_id", sa.String(), nullable=False),
        sa.Column("channel_type", sa.String(), nullable=False),
        sa.Column("si_unit", sa.String(), nullable=False),
        sa.Column("quantity_per_unit", sa.Numeric(), nullable=False),
        sa.Column("moq_units", sa.BigInteger(), nullable=False),
        sa.Column("lead_time_minutes", sa.BigInteger(), nullable=False),
        sa.Column("available_units", sa.BigInteger(), nullable=False),
        sa.Column("available_from", sa.DateTime(timezone=True)),
        sa.Column("available_until", sa.DateTime(timezone=True)),
        sa.Column("unit_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("normalized_price_per_si_unit_cents", sa.Numeric(), nullable=False),
        sa.Column("allergen_states_jsonb", JSONB(), nullable=False),
        sa.Column("payload_jsonb", JSONB(), nullable=False),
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
        schema=CORE,
    )
    op.create_index(
        "ix_supplier_offers_product_sku_uri", "supplier_offers", ["product_sku_uri"], schema=CORE
    )
    op.create_index(
        "ix_supplier_offers_ingredient_concept_uri",
        "supplier_offers",
        ["ingredient_concept_uri"],
        schema=CORE,
    )
    op.create_table(
        "traceability_events",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("traceability_lot_code", sa.String(), nullable=False),
        sa.Column("tlc_source_uri", sa.String(), nullable=False),
        sa.Column("product_sku_uri", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("seller_id", sa.String(), nullable=False),
        sa.Column("fulfillment_carrier_id", sa.String(), nullable=False),
        sa.Column("proof_hash_sha256", sa.String(), nullable=False),
        sa.Column("payload_jsonb", JSONB(), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('HARVESTING', 'COOLING', 'INITIAL_PACKING', "
            "'FIRST_LAND_BASED_RECEIVING', 'SHIPPING', 'RECEIVING', 'TRANSFORMATION')",
            name="ck_traceability_event_type",
        ),
        sa.CheckConstraint(
            "proof_hash_sha256 ~ '^[0-9a-f]{64}$'", name="ck_traceability_event_proof_hash"
        ),
        schema=CORE,
    )
    op.create_index(
        "ix_traceability_events_lot_time",
        "traceability_events",
        ["traceability_lot_code", "event_time"],
        schema=CORE,
    )
    op.create_index(
        "ix_traceability_events_product_sku_uri",
        "traceability_events",
        ["product_sku_uri"],
        schema=CORE,
    )
    op.create_index(
        "ix_traceability_events_event_time",
        "traceability_events",
        ["event_time"],
        schema=CORE,
    )
    op.execute("""CREATE TRIGGER reject_rewrite BEFORE UPDATE OR DELETE OR TRUNCATE
        ON canonical_core.traceability_events FOR EACH STATEMENT
        EXECUTE FUNCTION canonical_core.reject_rewrite()""")


def downgrade() -> None:
    op.drop_table("traceability_events", schema=CORE)
    op.drop_table("supplier_offers", schema=CORE)
