"""Weighted credit metering.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("api_keys_tier_valid", "api_keys", type_="check")
    op.drop_constraint("api_keys_usage_valid", "api_keys", type_="check")
    op.alter_column("api_keys", "monthly_quota", existing_type=sa.Integer(), nullable=True)
    op.add_column("api_keys", sa.Column("monthly_credit_quota", sa.Integer()))
    op.add_column("api_keys", sa.Column("daily_credit_quota", sa.Integer()))
    op.add_column("api_keys", sa.Column("rpm_limit", sa.Integer()))
    op.add_column(
        "api_keys",
        sa.Column("credits_used_month", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "api_keys",
        sa.Column("credits_used_today", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("api_keys", sa.Column("usage_day", sa.Date()))
    op.add_column(
        "api_keys",
        sa.Column("prepaid_credit_balance", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "api_keys",
        sa.Column("telemetry_event_counter", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("api_keys", sa.Column("data_license", sa.String(64)))
    op.add_column("api_keys", sa.Column("owner_email", sa.String(254)))
    # All SET expressions read the old tier. Keep explicit quota overrides from existing keys.
    op.execute("""
        UPDATE api_keys SET
            tier = CASE tier WHEN 'FREE_COMMONS' THEN 'SANDBOX' ELSE 'ENTERPRISE' END,
            monthly_credit_quota = CASE
                WHEN tier = 'FREE_COMMONS' AND monthly_quota = 100000 THEN 500
                WHEN tier = 'COMMERCIAL_METERED' AND monthly_quota = 1000000 THEN 1500000
                ELSE monthly_quota
            END,
            daily_credit_quota = CASE tier WHEN 'FREE_COMMONS' THEN 50 END,
            rpm_limit = CASE tier WHEN 'FREE_COMMONS' THEN 10 ELSE 1200 END,
            credits_used_month = requests_used,
            usage_day = (now() AT TIME ZONE 'UTC')::date,
            data_license = CASE tier WHEN 'FREE_COMMONS' THEN 'CC-BY-SA-4.0-NONCOMMERCIAL'
                                ELSE 'COMMERCIAL_CLEAN_ROOM' END
    """)
    for column, kind in (
        ("monthly_credit_quota", sa.Integer()),
        ("rpm_limit", sa.Integer()),
        ("usage_day", sa.Date()),
        ("data_license", sa.String(64)),
    ):
        op.alter_column("api_keys", column, existing_type=kind, nullable=False)
    op.alter_column(
        "api_keys",
        "usage_month",
        existing_type=sa.Date(),
        type_=sa.CHAR(7),
        postgresql_using="to_char(usage_month, 'YYYY-MM')",
    )
    op.create_check_constraint(
        "api_keys_tier_valid",
        "api_keys",
        "tier IN ('SANDBOX', 'MISSION_GRANT', 'CREDIT_PACK', 'STARTER', 'GROWTH', "
        "'SCALE', 'ENTERPRISE')",
    )
    op.create_check_constraint(
        "api_keys_usage_valid",
        "api_keys",
        "monthly_credit_quota >= 0 AND (daily_credit_quota IS NULL OR daily_credit_quota >= 0)"
        " AND rpm_limit > 0 AND credits_used_month >= 0 AND credits_used_today >= 0"
        " AND prepaid_credit_balance >= 0 AND telemetry_event_counter >= 0",
    )
    op.create_check_constraint(
        "api_keys_usage_month_valid", "api_keys", "usage_month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'"
    )
    op.create_table(
        "api_usage_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("api_key_id", sa.Uuid(), sa.ForeignKey("api_keys.id", ondelete="SET NULL")),
        sa.Column("route_key", sa.String(128), nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("status_code", sa.SmallInteger(), nullable=False),
        sa.Column("credits_charged", sa.Integer(), server_default="1", nullable=False),
        sa.Column("waiver_reason", sa.String(64)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_api_usage_events_created_at", "api_usage_events", ["created_at"])
    op.create_index(
        "ix_api_usage_events_key_created", "api_usage_events", ["api_key_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("api_usage_events")
    for name in ("api_keys_tier_valid", "api_keys_usage_valid", "api_keys_usage_month_valid"):
        op.drop_constraint(name, "api_keys", type_="check")
    op.alter_column(
        "api_keys",
        "usage_month",
        existing_type=sa.CHAR(7),
        type_=sa.Date(),
        postgresql_using="(usage_month || '-01')::date",
    )
    op.execute("""
        UPDATE api_keys SET
            tier = CASE WHEN tier IN ('SANDBOX', 'MISSION_GRANT') THEN 'FREE_COMMONS'
                        ELSE 'COMMERCIAL_METERED' END,
            monthly_quota = COALESCE(monthly_quota, GREATEST(1, monthly_credit_quota)),
            requests_used = credits_used_month
    """)
    op.alter_column("api_keys", "monthly_quota", existing_type=sa.Integer(), nullable=False)
    for column in (
        "monthly_credit_quota",
        "daily_credit_quota",
        "rpm_limit",
        "credits_used_month",
        "credits_used_today",
        "usage_day",
        "prepaid_credit_balance",
        "telemetry_event_counter",
        "data_license",
        "owner_email",
    ):
        op.drop_column("api_keys", column)
    op.create_check_constraint(
        "api_keys_tier_valid", "api_keys", "tier IN ('FREE_COMMONS', 'COMMERCIAL_METERED')"
    )
    op.create_check_constraint(
        "api_keys_usage_valid", "api_keys", "monthly_quota > 0 AND requests_used >= 0"
    )
