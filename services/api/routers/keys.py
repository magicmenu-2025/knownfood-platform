import secrets
from typing import Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select

from packages.core.enums import ApiTier
from packages.core.models import ApiKey
from services.api.auth.meter import Principal, key_hash, usage
from services.api.auth.plans import LIMITS, SANDBOX_DAILY
from services.api.dependencies import DB, require_principal

router = APIRouter(prefix="/v1/keys", tags=["Keys"])


@router.post("", status_code=201)
def issue(db: DB) -> dict[str, Any]:
    raw = "kf_" + secrets.token_urlsafe(32)
    quota, rpm = LIMITS[ApiTier.FREE]
    row = ApiKey(
        key_hash=key_hash(raw),
        prefix=raw[:12],
        tier=ApiTier.FREE,
        monthly_quota=quota,
        rate_limit_rpm=rpm,
    )
    db.add(row)
    return {
        "api_key": raw,
        "prefix": row.prefix,
        "tier": row.tier,
        "monthly_quota": quota,
        "rate_limit_rpm": rpm,
    }


@router.get("/usage", dependencies=[Depends(require_principal)])
def current_usage(request: Request, db: DB) -> dict[str, Any]:
    principal: Principal = request.state.principal
    now = db.scalar(select(func.clock_timestamp()))
    assert now is not None
    start, end = principal.period(now)
    prepaid = principal.pack_start is not None
    count = usage(db, principal.key_id, start)
    return {
        "tier": principal.plan or principal.tier,
        "used": count,
        "plan": principal.plan or ("sandbox" if principal.tier == ApiTier.FREE else principal.tier),
        "credit_period": "prepaid" if prepaid else "calendar_month",
        "credit_limit": principal.quota,
        "monthly_quota": 0 if prepaid else principal.quota,
        "batch_limit": principal.batch_limit,
        "daily_credit_limit": SANDBOX_DAILY if principal.tier == ApiTier.FREE else None,
        "remaining": 0 if now >= end else max(0, principal.quota - count),
        "rate_limit_rpm": principal.rpm,
        "period_start": start,
        "period_end": end,
    }
