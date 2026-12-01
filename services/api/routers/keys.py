import secrets
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Request

from packages.core.enums import ApiTier
from packages.core.models import ApiKey
from services.api.auth.meter import LIMITS, key_hash, month_start, next_month, usage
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
    principal = request.state.principal
    now = datetime.now(UTC)
    start = month_start(now)
    count = usage(db, principal.key_id, start)
    return {
        "tier": principal.tier,
        "used": count,
        "monthly_quota": principal.quota,
        "remaining": max(0, principal.quota - count),
        "rate_limit_rpm": principal.rpm,
        "period_start": start,
        "period_end": next_month(now),
    }
