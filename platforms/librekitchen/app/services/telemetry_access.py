from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request
from starlette.websockets import WebSocket

from app.db.models import KitchenTwin
from app.middleware.metering import Principal, load_meter
from app.services.metering_tiers import ApiTier


async def admit_stream(db: AsyncSession, request: Request | WebSocket, twin_id: UUID) -> bool:
    token = request.headers.get("x-api-key")
    meter = await load_meter(db, token) if token else None
    if meter is None or meter.rpm_remaining <= 0 or meter.quota_error():
        return False
    if not await db.scalar(
        select(KitchenTwin.id).where(
            KitchenTwin.id == twin_id, KitchenTwin.owner_id == meter.key.id
        )
    ):
        return False
    request.state.principal = Principal(meter.key.id, ApiTier(meter.key.tier))
    meter.charge()
    meter.record(db, "/v1/telemetry/stream/{twin_id}", "WEBSOCKET", 101, meter.credits)
    return True
