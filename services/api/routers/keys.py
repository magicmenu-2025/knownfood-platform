from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select

from packages.core.enums import ApiTier
from packages.core.models import ApiKey
from services.api.auth.meter import LIMITS, key_hash, month_start, next_month, usage
from services.api.auth.scopes import PUBLIC_SCOPES, KeyRequest, issue_token, verified_scopes
from services.api.dependencies import DB, require_principal

router = APIRouter(prefix="/v1/keys", tags=["Keys"])


@router.post("", status_code=201)
def issue(request: Request, db: DB, payload: KeyRequest | None = None) -> dict[str, Any]:
    scopes = set(payload.scopes) if payload else set(PUBLIC_SCOPES)
    reviewer = None
    if "rd:review" in scopes:
        auth = request.headers.get("authorization", "")
        token = auth.partition(" ")[2] if auth else request.headers.get("x-api-key", "")
        parent = (
            db.scalar(
                select(ApiKey)
                .where(ApiKey.key_hash == key_hash(token), ApiKey.status == "active")
                .with_for_update()
            )
            if token
            else None
        )
        if (
            parent is None
            or not parent.rd_reviewer_id
            or not scopes <= verified_scopes(token, True)
        ):
            raise HTTPException(
                403, "RD review requires a reviewer grant covering the requested scopes"
            )
        reviewer = parent.rd_reviewer_id
    raw = issue_token(scopes)
    quota, rpm = LIMITS[ApiTier.FREE]
    row = ApiKey(
        key_hash=key_hash(raw),
        prefix=raw[:12],
        tier=ApiTier.FREE,
        rd_reviewer_id=reviewer,
        monthly_quota=quota,
        rate_limit_rpm=rpm,
    )
    db.add(row)
    return {
        "api_key": raw,
        "scopes": sorted(scopes),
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
        "key_id": principal.key_id,
        "scopes": sorted(principal.scopes),
        "used": count,
        "monthly_quota": principal.quota,
        "remaining": max(0, principal.quota - count),
        "rate_limit_rpm": principal.rpm,
        "period_start": start,
        "period_end": next_month(now),
    }
