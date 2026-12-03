from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from pydantic import AwareDatetime, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import OpsClient
from app.db.models import Json, KitchenTwin, RunGraph, TelemetrySample
from app.services.dag_models import POSITIVE, InputModel, canonical_json
from app.services.dag_service import fail
from app.services.haccp_evaluator import assertion, digest, finish_if_proven
from openfood_schemas.ops import KitchenOpsV1
from openfood_schemas.traceability import Location, TraceabilityEventV1


class Receipt(InputModel):
    event_id: UUID
    allocation_id: str
    observed_at: AwareDatetime
    traceability_lot_code: str
    tlc_source: Location
    previous_source: Location
    quantity_si: POSITIVE
    custody_temp_c: Annotated[float, Field(ge=-273.15, le=1000)]


async def receive(
    db: AsyncSession, run: RunGraph, twin: KitchenTwin, receipt: Receipt, client: OpsClient
) -> Json:
    raw = receipt.model_dump(mode="json", exclude_none=True)
    prior = next(
        (
            r
            for r in run.receiving_traceability_refs_jsonb
            if r["event_id"] == str(receipt.event_id)
        ),
        None,
    )
    if prior:
        if prior["request_hash"] != digest(raw):
            raise fail(409, "RECEIPT_ID_REUSED")
        return prior
    if run.status != "RUNNING" or not run.started_at <= receipt.observed_at <= datetime.now(
        UTC
    ) + timedelta(seconds=1):
        raise fail(409, "OUTSIDE_RUN_WINDOW")
    a = next(
        (
            a
            for a in run.sourcing_plan_jsonb["allocations"]
            if a["allocation_id"] == receipt.allocation_id and a["source"] == "OFFER"
        ),
        None,
    )
    if a is None:
        raise fail(422, "UNKNOWN_OFFER_ALLOCATION")
    qr = a["qr_payload"]
    if qr and (
        qr["traceability_lot_code"] != receipt.traceability_lot_code
        or qr["tlc_source_uri"] != str(receipt.tlc_source.uri)
    ):
        raise fail(422, "LOT_MISMATCH")
    accepted = sum(
        r["quantity_si"]
        for r in run.receiving_traceability_refs_jsonb
        if r["allocation_id"] == a["allocation_id"] and r["passed"]
    )
    if accepted + receipt.quantity_si > a["ordered_quantity_si"]:
        raise fail(409, "RECEIPT_EXCEEDS_ALLOCATION")
    payload = {
        "event_id": str(receipt.event_id),
        "event_type": "RECEIVING",
        "event_time": raw["observed_at"],
        "product_sku_uri": a["sku"],
        "traceability_lot_code": receipt.traceability_lot_code,
        "tlc_source": raw["tlc_source"],
        "event_location": {
            "location_id": str(twin.id),
            "name": twin.name,
            "uri": f"urn:uuid:{twin.id}",
            "gln": twin.gln,
        },
        "seller_id": a["seller_id"],
        "fulfillment_carrier_id": a["fulfillment_carrier_id"],
        "custody_temp_c": receipt.custody_temp_c,
        "immediate_previous_source": raw["previous_source"],
        "librekitchen_run_graph_id": f"lk:run:{run.id}",
        "kdes": {
            "product_description": a["sku"],
            "quantity": receipt.quantity_si,
            "unit_of_measure": a["unit_si"],
        },
        "reference_documents": [
            {"document_type": "LOT_RECORD", "document_number": receipt.traceability_lot_code}
        ],
        "epcis_metadata": {
            "epcis_version": "2.0",
            "event_id_uri": f"urn:uuid:{receipt.event_id}",
            "biz_step_uri": "https://ref.gs1.org/cbv/BizStep-receiving",
        },
    }
    event = TraceabilityEventV1.model_validate({**payload, "proof_hash_sha256": digest(payload)})
    node_id = "receive-" + receipt.event_id.hex
    limit = a["temperature_limit_c"]
    if a.get("cold_chain_capability") in {"REFRIGERATED", "FROZEN"} or (
        limit is not None and limit <= 5
    ):
        limit = min(5.0, limit if limit is not None else 5.0)
    passed = limit is None or receipt.custody_temp_c <= limit
    telemetry = {
        "type": "TELEMETRY_EVENT",
        "telemetry_event_id": str(receipt.event_id),
        "observed_at": raw["observed_at"],
        "node_id": node_id,
        "station_id": "receiving",
        "run_graph_id": f"lk:run:{run.id}",
        "metric": "TEMPERATURE",
        "value": receipt.custody_temp_c,
        "unit": "Cel",
    }
    KitchenOpsV1.model_validate(telemetry)

    await db.execute(
        text("SELECT ensure_telemetry_month(:day)"),
        {"day": receipt.observed_at.astimezone(UTC).date()},
    )
    db.add(
        TelemetrySample(
            id=receipt.event_id,
            ts=receipt.observed_at,
            twin_id=twin.id,
            run_graph_id=run.id,
            run_node_id=node_id,
            sensor_id="receiving",
            sample_jsonb={"event": telemetry, "measurement": "receiving"},
        )
    )
    proof = assertion(
        run,
        node_id,
        "FSMA_RECEIVING_TEMP" if limit is not None else "FSMA_RECEIVING",
        passed,
        {
            "event_ids": [str(receipt.event_id)],
            "traceability_event": event.model_dump(mode="json", exclude_none=True),
            "sample": telemetry,
            "max_receiving_temp_c": limit,
        },
    )
    db.add(proof)
    record = {
        "allocation_id": a["allocation_id"],
        "event_id": str(receipt.event_id),
        "request_hash": digest(raw),
        "receipt_node": node_id,
        "proof_hash_sha256": proof.proof_hash_sha256,
        "traceability_lot_code": receipt.traceability_lot_code,
        "quantity_si": receipt.quantity_si,
        "passed": passed,
    }
    run.receiving_traceability_refs_jsonb = [*run.receiving_traceability_refs_jsonb, record]
    await db.flush()
    await finish_if_proven(db, run)
    # KnownFood replays identical event IDs after a remote success/local commit interruption.
    confirmed = await client.create_traceability_event(event)
    if confirmed != event:
        raise fail(502, "RECEIVING_ACK_MISMATCH")
    await db.execute(
        text("SELECT pg_notify(:channel,:event)"),
        {
            "channel": "lk_twin_" + twin.id.hex,
            "event": canonical_json({"event": telemetry, "measurement": "receiving"}),
        },
    )
    return record
