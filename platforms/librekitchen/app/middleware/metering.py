import hashlib
import logging
import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse, PlainTextResponse, Response

from app.config import Settings
from app.db.models import AnonymousUsage, ApiKey, ApiUsageEvent
from app.services.metering_tiers import PUBLIC_LICENSE, TIERS, ApiTier

logger = logging.getLogger(__name__)

ORDER_ROUTES = {
    "/v1/runs/compile",
    "/v1/sourcing/consolidate-prep-window",
    "/v1/reservations/persona-handoff",
}
TELEMETRY_ROUTE = "/v1/telemetry/ingest"
CONTRIBUTION_ROUTE = re.compile(r"/v1/(?:revisions/[^/]+/attest|pull-requests/[^/]+/merge)")
CONTRIBUTE_TO_EARN = "CONTRIBUTE_TO_EARN"


@dataclass(frozen=True)
class Principal:
    id: UUID
    tier: ApiTier


def key_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def issue_api_key(
    session: AsyncSession,
    settings: Settings,
    owner_name: str,
    tier: ApiTier = ApiTier.SANDBOX,
    monthly_quota: int | None = None,
    signer_role: str | None = None,
    public_key_pem: str | None = None,
    *,
    prepaid_credits: int = 0,
    owner_email: str | None = None,
) -> tuple[ApiKey, str]:
    config = TIERS[tier]
    today = datetime.now(UTC).date()
    token = "lk_" + secrets.token_urlsafe(32)
    entry = ApiKey(
        key_hash=key_hash(token),
        owner_name=owner_name,
        owner_email=owner_email,
        tier=tier,
        monthly_credit_quota=config.monthly_credit_quota
        if monthly_quota is None
        else monthly_quota,
        daily_credit_quota=config.daily_credit_quota,
        rpm_limit=config.rpm_limit,
        data_license=config.data_license,
        usage_month=today.strftime("%Y-%m"),
        usage_day=today,
        prepaid_credit_balance=prepaid_credits,
        signer_role=signer_role,
        public_key_pem=public_key_pem,
    )
    session.add(entry)
    await session.flush()
    return entry, token


def public_read(request: Request) -> bool:
    if request.method != "GET":
        return False
    parts = request.url.path.strip("/").split("/")
    if parts[:2] == ["v1", "diets"] and len(parts) in {2, 3}:
        return True
    return (
        parts[:2] == ["v1", "dags"]
        and (len(parts) in {2, 3} or (len(parts) == 4 and parts[3] == "pull-requests"))
    ) or (len(parts) == 4 and parts[:2] == ["v1", "revisions"] and parts[3] == "verify")


def route_weight(method: str, path: str) -> int:
    if not path.startswith("/v1/"):
        return 0
    if method in {"GET", "HEAD", "OPTIONS"}:
        return 5 if method == "GET" and re.fullmatch(r"/v1/runs/[^/]+/fhir-intake", path) else 1
    if method == "POST":
        if path in ORDER_ROUTES:
            return 10
        if path == "/v1/compile/evaluate":
            return 5
        if path == TELEMETRY_ROUTE:
            return 0
    return 2


def require_principal(request: Request) -> Principal:
    principal: Principal | None = getattr(request.state, "principal", None)
    if principal is None:
        raise HTTPException(401, detail={"code": "API_KEY_REQUIRED"})
    return principal


@dataclass
class CreditMeter:
    key: ApiKey
    now: datetime
    rpm_remaining: int
    credits: int = 1
    telemetry_events: int = 0
    waived: bool = False

    @property
    def monthly_remaining(self) -> int:
        return max(0, self.key.monthly_credit_quota - self.key.credits_used_month)

    @property
    def remaining(self) -> int:
        prepaid = self.key.prepaid_credit_balance if self.key.tier != ApiTier.SANDBOX else 0
        return self.monthly_remaining + prepaid

    @property
    def daily_remaining(self) -> int | None:
        quota = self.key.daily_credit_quota
        return None if quota is None else max(0, quota - self.key.credits_used_today)

    def quota_error(self) -> str | None:
        daily = self.daily_remaining
        if daily is not None and self.credits > daily:
            return "DAILY_CREDIT_QUOTA_EXCEEDED"
        if self.credits > self.remaining:
            return "MONTHLY_CREDIT_QUOTA_EXCEEDED"
        return None

    def charge(self) -> None:
        self.key.prepaid_credit_balance -= max(0, self.credits - self.monthly_remaining)
        self.key.credits_used_month += self.credits
        self.key.credits_used_today += self.credits
        self.key.telemetry_event_counter += self.telemetry_events

    def record(
        self, session: AsyncSession, route_key: str, method: str, status: int, charged: int
    ) -> None:
        session.add(
            ApiUsageEvent(
                api_key_id=self.key.id,
                route_key=route_key,
                method=method,
                status_code=status,
                credits_charged=charged,
                waiver_reason=CONTRIBUTE_TO_EARN if self.waived else None,
                created_at=self.now,
            )
        )


async def load_meter(session: AsyncSession, token: str) -> CreditMeter | None:
    # FOR NO KEY UPDATE serializes admission per key while allowing endpoint FK inserts.
    key = await session.scalar(
        select(ApiKey)
        .where(ApiKey.key_hash == key_hash(token), ApiKey.is_active)
        .with_for_update(key_share=True)
    )
    if key is None:
        return None
    now = datetime.now(UTC)
    today = now.date()
    month = today.strftime("%Y-%m")
    if key.usage_month != month:
        key.usage_month = month
        key.credits_used_month = 0
    if key.usage_day != today:
        key.usage_day = today
        key.credits_used_today = 0
    minute = now.replace(second=0, microsecond=0)
    used_this_minute = await session.scalar(
        select(func.count())
        .select_from(ApiUsageEvent)
        .where(
            ApiUsageEvent.api_key_id == key.id,
            ApiUsageEvent.created_at >= minute,
            ApiUsageEvent.created_at < minute + timedelta(minutes=1),
        )
    )
    return CreditMeter(key, now, key.rpm_limit - (used_this_minute or 0))


def meter_orders(request: Request, count: int) -> None:
    meter: CreditMeter = request.state.credit_meter
    meter.credits = 10 + 2 * max(0, count - 3)
    if code := meter.quota_error():
        raise HTTPException(429, detail={"code": code})


def meter_telemetry(request: Request, ingested: int) -> None:
    meter: CreditMeter = request.state.credit_meter
    meter.telemetry_events = ingested
    meter.credits = (meter.key.telemetry_event_counter % 100 + ingested) // 100
    if code := meter.quota_error():
        raise HTTPException(429, detail={"code": code})


def waive_contribution(request: Request) -> None:
    """Mark a successful contribution after the endpoint verifies and commits it."""
    meter: CreditMeter = request.state.credit_meter
    meter.waived = True


def with_headers(
    response: Response,
    license_name: str = "",
    used: int = 0,
    remaining: int = 0,
    daily_remaining: int | None = None,
    rate_remaining: int = 0,
) -> Response:
    response.headers["X-Credits-Used"] = str(used)
    response.headers["X-Credits-Remaining"] = str(remaining)
    response.headers["X-Data-License"] = license_name
    response.headers["X-RateLimit-Remaining"] = str(rate_remaining)
    if daily_remaining is not None:
        response.headers["X-Credits-Daily-Remaining"] = str(daily_remaining)
    return response


def error_response(status: int, code: str) -> JSONResponse:
    return JSONResponse({"detail": {"code": code}}, status_code=status)


def route_key(request: Request) -> str:
    return str(getattr(request.scope.get("route"), "path", "/v1/{path}"))


async def endpoint_response(request: Request, call_next: RequestResponseEndpoint) -> Response:
    try:
        return await call_next(request)
    except Exception:
        logger.exception("API endpoint failed")
        return PlainTextResponse("Internal Server Error", status_code=500)


class MeteringMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not request.url.path.startswith("/v1/"):
            return await call_next(request)

        token = request.headers.get("X-API-Key")
        if token is None and not public_read(request):
            return with_headers(error_response(401, "API_KEY_REQUIRED"))
        try:
            if token is None:
                return await self._public(request, call_next)
            return await self._authenticated(request, call_next, token)
        except Exception:
            logger.exception("API metering failed")
            return with_headers(PlainTextResponse("Internal Server Error", status_code=500))

    async def _authenticated(
        self, request: Request, call_next: RequestResponseEndpoint, token: str
    ) -> Response:
        sessions: async_sessionmaker[AsyncSession] = request.app.state.metering_sessions
        async with sessions.begin() as session:
            meter = await load_meter(session, token)
            if meter is None:
                return with_headers(error_response(401, "INVALID_API_KEY"))

            path = request.url.path.rstrip("/")
            meter.credits = route_weight(request.method, path)
            contribution = request.method == "POST" and CONTRIBUTION_ROUTE.fullmatch(path)
            quota_error = None if contribution else meter.quota_error()
            charged = 0
            if meter.rpm_remaining <= 0:
                response: Response = error_response(429, quota_error or "RATE_LIMIT_EXCEEDED")
            else:
                if quota_error:
                    response = error_response(429, quota_error)
                else:
                    response, charged = await self._meter_endpoint(request, call_next, meter)
                meter.record(
                    session, route_key(request), request.method[:16], response.status_code, charged
                )
                meter.rpm_remaining -= 1
            return with_headers(
                response,
                meter.key.data_license,
                charged,
                meter.remaining,
                meter.daily_remaining,
                max(0, min(meter.remaining, meter.rpm_remaining)),
            )

    @staticmethod
    async def _meter_endpoint(
        request: Request, call_next: RequestResponseEndpoint, meter: CreditMeter
    ) -> tuple[Response, int]:
        request.state.principal = Principal(meter.key.id, ApiTier(meter.key.tier))
        request.state.credit_meter = meter
        response = await endpoint_response(request, call_next)
        meter.waived = meter.waived and response.status_code < 400
        if meter.waived or response.status_code >= 500:
            return response, 0
        if code := meter.quota_error():
            return error_response(429, code), 0
        meter.charge()
        return response, meter.credits

    async def _public(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        sessions: async_sessionmaker[AsyncSession] = request.app.state.metering_sessions
        settings: Settings = request.app.state.settings
        peer = request.client.host if request.client else "anonymous"
        quota = settings.anonymous_monthly_quota
        month = datetime.now(UTC).date().replace(day=1)
        async with sessions.begin() as session:
            used = await session.scalar(
                insert(AnonymousUsage)
                .values(ip_hash=key_hash(peer), usage_month=month, requests_used=1)
                .on_conflict_do_update(
                    index_elements=[AnonymousUsage.ip_hash, AnonymousUsage.usage_month],
                    set_={"requests_used": AnonymousUsage.requests_used + 1},
                    where=AnonymousUsage.requests_used < quota,
                )
                .returning(AnonymousUsage.requests_used)
            )
        if used is None:
            return with_headers(error_response(429, "QUOTA_EXCEEDED"), PUBLIC_LICENSE)

        response = await endpoint_response(request, call_next)
        async with sessions.begin() as session:
            session.add(
                ApiUsageEvent(
                    route_key=route_key(request),
                    method=request.method,
                    status_code=response.status_code,
                    credits_charged=0,
                )
            )
        return with_headers(response, PUBLIC_LICENSE, rate_remaining=quota - used)
