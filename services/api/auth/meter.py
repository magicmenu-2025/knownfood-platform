import hashlib
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from packages.core.enums import ApiTier
from packages.core.models import ApiKey, ApiUsageEvent

LIMITS = {ApiTier.FREE: (5000, 60), ApiTier.DEV: (50000, 300)}
LOG = logging.getLogger("knownfood.meter")


@dataclass(frozen=True)
class Principal:
    key_id: UUID
    tier: ApiTier
    reviewer_id: str | None
    quota: int
    rpm: int


class AdmissionError(Exception):
    def __init__(self, status: int, reason: str, retry_after: int | None = None):
        self.status, self.reason, self.retry_after = status, reason, retry_after


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def month_start(now: datetime) -> datetime:
    return now.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def next_month(now: datetime) -> datetime:
    return month_start(month_start(now) + timedelta(days=32))


def usage(db: Session, key_id: UUID, since: datetime) -> int:
    return int(
        db.scalar(
            select(func.coalesce(func.sum(ApiUsageEvent.units), 0)).where(
                ApiUsageEvent.api_key_id == key_id, ApiUsageEvent.occurred_at >= since
            )
        )
        or 0
    )


def admit(engine: Engine, key: str, route: str, billable: bool) -> tuple[Principal, UUID | None]:
    with Session(engine) as db, db.begin():
        row = db.scalar(
            select(ApiKey)
            .where(ApiKey.key_hash == key_hash(key), ApiKey.status == "active")
            .with_for_update()
        )
        if row is None:
            raise AdmissionError(401, "Invalid API key")
        tier_quota, tier_rpm = LIMITS.get(row.tier, (row.monthly_quota, row.rate_limit_rpm))
        quota, rpm = min(tier_quota, row.monthly_quota), min(tier_rpm, row.rate_limit_rpm)
        principal = Principal(row.id, row.tier, row.rd_reviewer_id, quota, rpm)
        event = None
        if billable:
            now = db.scalar(select(func.clock_timestamp()))
            assert now is not None
            if usage(db, row.id, month_start(now)) >= quota:
                raise AdmissionError(
                    429,
                    "Monthly quota exceeded",
                    max(1, int((next_month(now) - now).total_seconds())),
                )
            if usage(db, row.id, now - timedelta(seconds=60)) >= rpm:
                raise AdmissionError(429, "Rate limit exceeded", 60)
            event = uuid4()
            db.add(
                ApiUsageEvent(
                    api_key_id=row.id,
                    request_id=event,
                    occurred_at=now,
                    route=route,
                    status_code=500,
                    units=1,
                )
            )
        return principal, event


def stripe_event(
    event_id: UUID, key_id: UUID, timestamp: datetime, units: int
) -> dict[str, object]:
    """Build a Stripe meter-event envelope; billing integration resolves the customer binding."""
    return {
        "event_name": "knownfood_api_requests",
        "identifier": str(event_id),
        "timestamp": int(timestamp.timestamp()),
        "payload": {"api_key_id": str(key_id), "value": str(units)},
    }


def finish(engine: Engine, event_id: UUID, status: int) -> None:
    with Session(engine) as db, db.begin():
        row = db.execute(
            update(ApiUsageEvent)
            .where(ApiUsageEvent.request_id == event_id)
            .values(status_code=status)
            .returning(ApiUsageEvent.api_key_id, ApiUsageEvent.occurred_at, ApiUsageEvent.units)
        ).one()
    LOG.info("api_usage", extra={"meter_event": stripe_event(event_id, row[0], row[1], row[2])})
