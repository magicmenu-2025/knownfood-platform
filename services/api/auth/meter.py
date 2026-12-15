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
from services.api.auth.scopes import verified_scopes

LIMITS = {ApiTier.FREE: (500, 10), ApiTier.DEV: (50000, 300)}
LOG = logging.getLogger("knownfood.meter")


@dataclass(frozen=True)
class Principal:
    key_id: UUID
    tier: ApiTier
    reviewer_id: str | None
    quota: int
    rpm: int
    scopes: frozenset[str]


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


def admit(
    engine: Engine, key: str, route: str, billable: bool, batch_size: int | None = None
) -> tuple[Principal, UUID | None]:
    with Session(engine) as db, db.begin():
        row = db.scalar(
            select(ApiKey)
            .where(ApiKey.key_hash == key_hash(key), ApiKey.status == "active")
            .with_for_update()
        )
        if row is None:
            raise AdmissionError(401, "Invalid API key")
        tier_quota, tier_rpm = LIMITS.get(row.tier, (row.monthly_quota, row.rate_limit_rpm))
        legacy = key.startswith("kf_") and not key.startswith("kf_v1.")
        if legacy and row.tier == ApiTier.FREE:
            tier_quota, tier_rpm = 5000, 60
        quota, rpm = min(tier_quota, row.monthly_quota), min(tier_rpm, row.rate_limit_rpm)
        scopes = verified_scopes(key, bool(row.rd_reviewer_id))
        if route != "GET /v1/keys/usage":
            required = "rd:review" if route.endswith("/reviews") else "food:read"
            if required not in scopes:
                raise AdmissionError(403, "Missing scope " + required)
        principal = Principal(row.id, row.tier, row.rd_reviewer_id, quota, rpm, scopes)
        event = None
        if billable:
            now = db.scalar(select(func.clock_timestamp()))
            assert now is not None
            units = 2 if route == "GET /v1/search" or route.endswith(("/graph", "/versions")) else 1
            if legacy:
                units = 1
            if route.startswith("POST /v1/diets/"):
                units = {"resolve-stack":2,"check-conflicts":2,"evaluate-product":2,
                         "evaluate-recipe":3,"adapt-recipe":5,"fhir/nutrition-order":3}.get(
                             route.removeprefix("POST /v1/diets/"),1)
            units = {"POST /v1/pairings/compose": 3, "POST /v1/pairings/audit": 2,
                     "POST /v1/plating/specify": 3, "POST /v1/plating/audit": 5}.get(route.rstrip("/"), units)
            if batch_size is not None and not legacy:
                maximum = 5 if row.tier == ApiTier.FREE else 100
                if batch_size > maximum:
                    raise AdmissionError(422, f"Batch limit is {maximum} items")
                units = max(2, batch_size)
            if usage(db, row.id, month_start(now)) + units > quota:
                raise AdmissionError(
                    429,
                    "Monthly quota exceeded",
                    max(1, int((next_month(now) - now).total_seconds())),
                )
            midnight = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
            if not legacy and row.tier == ApiTier.FREE and usage(db, row.id, midnight) + units > 50:
                retry = max(1, int((midnight + timedelta(days=1) - now).total_seconds()))
                raise AdmissionError(429, "Daily quota exceeded", retry)
            requests = db.scalar(
                select(func.count())
                .select_from(ApiUsageEvent)
                .where(
                    ApiUsageEvent.api_key_id == row.id,
                    ApiUsageEvent.occurred_at >= now - timedelta(seconds=60),
                )
            )
            if requests is not None and requests >= rpm:
                raise AdmissionError(429, "Rate limit exceeded", 60)
            event = uuid4()
            db.add(
                ApiUsageEvent(
                    api_key_id=row.id,
                    request_id=event,
                    occurred_at=now,
                    route=route,
                    status_code=500,
                    units=units,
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
