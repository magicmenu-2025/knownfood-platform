import asyncio
import json
import logging
import os
from datetime import UTC, date, datetime
from typing import Annotated, Any
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, Request, WebSocket, WebSocketDisconnect
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dags import DB, Actor
from app.api.personas import secret
from app.clients.knownfood import OpsClient
from app.db.models import ComplianceAssertion, Json, KitchenTwin, ReservationRequest, RunGraph
from app.middleware.metering import meter_orders, meter_telemetry
from app.services.capabilities import Inventory, Order, RunInput, TwinInput, twin_wire
from app.services.dag_models import InputModel
from app.services.dag_service import fail
from app.services.fhir_intake_emitter import emit_intake
from app.services.haccp_evaluator import assertion_wire, ingest
from app.services.receiving import Receipt, receive
from app.services.run_merger import compile_run, run_view
from app.services.sourcing_resolver import build_consolidated_prep_window_batch
from app.services.telemetry_access import admit_stream
from services.edge_bridge.adapters import Reading

router = APIRouter(prefix="/v1", tags=["Kitchen operations"])
logger = logging.getLogger(__name__)


def supply_client(request: Request) -> OpsClient:
    client: OpsClient = request.app.state.knownfood
    return client


Supply = Annotated[OpsClient, Depends(supply_client)]


async def owned_twin(
    db: AsyncSession, twin_id: UUID, owner: UUID, lock: bool = False
) -> KitchenTwin:
    query = select(KitchenTwin).where(KitchenTwin.id == twin_id, KitchenTwin.owner_id == owner)
    twin = await db.scalar(query.with_for_update() if lock else query)
    if twin is None:
        raise fail(404, "TWIN_NOT_FOUND")
    return twin


async def owned_run(db: AsyncSession, run_id: UUID, owner: UUID, lock: bool = False) -> RunGraph:
    query = (
        select(RunGraph)
        .join(KitchenTwin)
        .where(RunGraph.id == run_id, KitchenTwin.owner_id == owner)
    )
    run = await db.scalar(query.with_for_update(of=RunGraph) if lock else query)
    if run is None:
        raise fail(404, "RUN_NOT_FOUND")
    return run


def twin_view(t: KitchenTwin) -> Json:
    return {
        "id": t.id,
        "name": t.name,
        "gln": t.gln,
        "kitchen_type": t.kitchen_type,
        "geo": t.geo_jsonb,
        "zones": t.zones_jsonb,
        "equipment": t.equipment_jsonb,
        "inventory": t.inventory_jsonb,
        "ops_v1": twin_wire(t),
    }


@router.post("/twins", status_code=201)
async def create_twin(db: DB, actor: Actor, body: TwinInput) -> Json:
    twin = body.record(actor.id, uuid4())
    view = twin_view(twin)
    db.add(twin)
    await db.commit()
    return view


@router.get("/twins")
async def twins(db: DB, actor: Actor) -> list[Json]:
    return [
        twin_view(t)
        for t in await db.scalars(
            select(KitchenTwin).where(KitchenTwin.owner_id == actor.id).order_by(KitchenTwin.id)
        )
    ]


@router.patch("/twins/{twin_id}/inventory")
async def inventory(db: DB, actor: Actor, twin_id: UUID, body: Inventory) -> Json:
    twin = await owned_twin(db, twin_id, actor.id, True)
    twin.inventory_jsonb = body.model_dump(mode="json")["inventory"]
    await db.commit()
    return twin_view(twin)


@router.post("/runs/compile", status_code=201)
async def compile_orders(
    db: DB, actor: Actor, body: RunInput, request: Request, client: Supply
) -> Json:
    meter_orders(request, len(body.orders))
    twin = await owned_twin(db, body.twin_id, actor.id, True)
    try:
        run = await compile_run(db, twin, body.orders, client, secret(request), actor.id)
    except (httpx.HTTPError, KeyError) as exc:
        raise fail(503, "SOURCING_UPSTREAM_UNAVAILABLE") from exc
    view = run_view(run)
    view["reservations"] = [
        {"id": r.id, "reservation_ref": r.reservation_ref}
        for r in await db.scalars(
            select(ReservationRequest).where(ReservationRequest.run_graph_id == run.id)
        )
    ]
    await db.commit()
    return view


@router.get("/runs/{run_id}")
async def get_run(db: DB, actor: Actor, run_id: UUID) -> Json:
    return run_view(await owned_run(db, run_id, actor.id))


@router.post("/runs/{run_id}/receive")
async def receiving(db: DB, actor: Actor, run_id: UUID, body: Receipt, client: Supply) -> Json:
    run = await owned_run(db, run_id, actor.id, True)
    twin = await owned_twin(db, run.twin_id, actor.id)
    try:
        result = await receive(db, run, twin, body, client)
    except httpx.HTTPError as exc:
        raise fail(503, "TRACEABILITY_UPSTREAM_UNAVAILABLE") from exc
    await db.commit()
    return result


async def assertions(db: AsyncSession, run: RunGraph) -> list[ComplianceAssertion]:
    return list(
        await db.scalars(
            select(ComplianceAssertion)
            .where(ComplianceAssertion.run_graph_id == run.id)
            .order_by(ComplianceAssertion.evaluated_at, ComplianceAssertion.id)
        )
    )


@router.get("/runs/{run_id}/compliance")
async def compliance(db: DB, actor: Actor, run_id: UUID) -> Json:
    run = await owned_run(db, run_id, actor.id)
    return {
        "status": run.status,
        "assertions": [
            {
                "assertion_type": r.assertion_type,
                "passed": r.passed,
                "evidence_window": r.evidence_window_jsonb,
                **assertion_wire(r),
            }
            for r in await assertions(db, run)
        ],
    }


@router.get("/runs/{run_id}/fhir-intake")
async def intake(db: DB, actor: Actor, run_id: UUID, order_id: str) -> Json:
    run = await owned_run(db, run_id, actor.id)
    return emit_intake(run, order_id, await assertions(db, run))


class Handoff(Order):
    twin_id: UUID


@router.post("/reservations/persona-handoff", status_code=201)
async def handoff(db: DB, actor: Actor, request: Request, client: Supply, body: Handoff) -> Json:
    if body.reservation is None:
        raise fail(422, "RESERVATION_REQUIRED")
    result = await compile_orders(
        db, actor, RunInput(twin_id=body.twin_id, orders=[body]), request, client
    )
    return {**result["reservations"][0], "run_graph_id": result["id"]}


@router.get("/reservations/{reservation_id}/prep-card")
async def get_card(db: DB, actor: Actor, reservation_id: UUID) -> Json:
    row = await db.scalar(
        select(ReservationRequest)
        .join(KitchenTwin)
        .where(ReservationRequest.id == reservation_id, KitchenTwin.owner_id == actor.id)
    )
    if not row:
        raise fail(404, "RESERVATION_NOT_FOUND")
    return {
        **row.prep_card_jsonb,
        "pricing_model": row.pricing_model,
        "guest_sourcing_surcharge_cents": row.guest_sourcing_surcharge_cents,
        "restaurant_fee_cents": row.restaurant_fee_cents,
    }


class Window(InputModel):
    twin_ids: list[UUID] = Field(min_length=1, max_length=100)
    service_date: date | None = None


@router.post("/sourcing/consolidate-prep-window")
async def consolidate(db: DB, actor: Actor, body: Window, request: Request) -> Json:
    routes = await build_consolidated_prep_window_batch(
        db, body.twin_ids, actor.id, datetime.now(UTC), service_date=body.service_date
    )
    orders = {
        (stop["twin_id"], pickup["reservation_ref"])
        for route in routes
        for stop in route["stops"]
        for pickup in stop["pickups"]
    }
    meter_orders(request, len(orders))
    await db.commit()
    return {"routes": routes}


class TelemetryBatch(InputModel):
    events: list[Reading] = Field(min_length=1, max_length=1000)


@router.post("/telemetry/ingest")
async def ingest_reading(
    db: DB, actor: Actor, body: Reading | TelemetryBatch, request: Request
) -> Json:
    samples = body.events if isinstance(body, TelemetryBatch) else [body]
    results: list[Json] = []
    ingested: list[Reading] = []
    for sample in samples:
        try:
            run_id = UUID(sample.event.run_graph_id.removeprefix("lk:run:"))
        except ValueError as exc:
            raise fail(422, "INVALID_RUN_ID") from exc
        run = await owned_run(db, run_id, actor.id, True)
        result = await ingest(db, run, sample)
        results.append(result)
        if not result["replayed"]:
            ingested.append(sample)
    meter_telemetry(request, len(ingested))
    await db.commit()
    if os.getenv("WS_CALLBACK_URL"):
        from app.aws_runtime import broadcast

        for sample in ingested:
            try:
                await asyncio.to_thread(broadcast, sample)
            except Exception:
                logger.exception("Could not broadcast committed telemetry")
    return (
        {"ingested": len(ingested), "results": results}
        if isinstance(body, TelemetryBatch)
        else results[0]
    )


@router.websocket("/telemetry/stream/{twin_id}")
async def stream(ws: WebSocket, twin_id: UUID) -> None:
    sessions = ws.app.state.sessions
    async with sessions.begin() as db:
        if not await admit_stream(db, ws, twin_id):
            await ws.close(code=1008)
            return
    channel = "lk_twin_" + twin_id.hex
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=256)

    def notify(conn: Any, pid: int, name: str, payload: str) -> None:
        if queue.full():
            queue.get_nowait()
            queue.put_nowait('{"type":"STREAM_OVERFLOW"}')
        else:
            queue.put_nowait(payload)

    async with ws.app.state.stream_engine.connect() as conn:
        driver = (await conn.get_raw_connection()).driver_connection
        await driver.add_listener(channel, notify)
        await ws.accept()
        incoming = asyncio.create_task(ws.receive())
        next_sample = asyncio.create_task(queue.get())
        try:
            while True:
                done, _ = await asyncio.wait(
                    {incoming, next_sample}, return_when=asyncio.FIRST_COMPLETED
                )
                if incoming in done:
                    if incoming.result()["type"] == "websocket.disconnect":
                        break
                    incoming = asyncio.create_task(ws.receive())
                if next_sample in done:
                    await ws.send_json(json.loads(next_sample.result()))
                    next_sample = asyncio.create_task(queue.get())
        except (WebSocketDisconnect, OSError):
            pass
        finally:
            incoming.cancel()
            next_sample.cancel()
            await asyncio.gather(incoming, next_sample, return_exceptions=True)
            await driver.remove_listener(channel, notify)
