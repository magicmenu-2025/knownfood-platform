import hashlib
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from graphlib import TopologicalSorter
from uuid import UUID, uuid4

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ComplianceAssertion, DagRevision, Json, RunGraph, TelemetrySample
from app.services.dag_models import canonical_json
from app.services.dag_service import fail
from app.services.trust_service import TrustService
from openfood_schemas.ops import KitchenOpsV1
from services.edge_bridge.adapters import Reading

MAX_SAMPLE_GAP = timedelta(seconds=5)


def digest(data: Json) -> str:
    return hashlib.sha256(canonical_json(data).encode()).hexdigest()


def assertion(
    run: RunGraph, node_id: str, rule: str, passed: bool, evidence: Json
) -> ComplianceAssertion:
    proof = digest(
        {
            "run_graph_id": str(run.id),
            "run_node_id": node_id,
            "assertion_type": rule,
            "passed": passed,
            "evidence": evidence,
        }
    )
    return ComplianceAssertion(
        id=uuid4(),
        run_graph_id=run.id,
        run_node_id=node_id,
        assertion_type=rule,
        passed=passed,
        evidence_window_jsonb=evidence,
        proof_hash_sha256=proof,
    )


def assertion_wire(row: ComplianceAssertion) -> Json:
    wire = {
        "type": "COMPLIANCE_ASSERTION",
        "assertion_id": str(row.id),
        "run_graph_id": f"lk:run:{row.run_graph_id}",
        "asserted_at": row.evaluated_at.isoformat(),
        "rule_uri": "urn:librekitchen:rule:" + row.assertion_type,
        "node_id": row.run_node_id,
        "status": "PASS" if row.passed else "FAIL",
        "telemetry_event_ids": row.evidence_window_jsonb["event_ids"],
        "proof_hash_sha256": row.proof_hash_sha256,
    }
    KitchenOpsV1.model_validate(wire)
    return wire


async def finish_if_proven(db: AsyncSession, run: RunGraph) -> None:
    if run.status != "RUNNING" or run.sourcing_plan_jsonb["unresolved_gaps"]:
        return
    checks: dict[str, set[str]] = {o["order_id"]: set() for o in run.source_orders_jsonb}
    for node in run.merged_graph_jsonb["nodes"]:
        criteria = node.get("step", {}).get("exit_criteria", {})
        if set(criteria) - {"min_internal_temp_c", "hold_seconds", "duration_seconds"}:
            return  # This run also needs evidence outside the thermal evaluator.
        if criteria and "min_internal_temp_c" not in criteria:
            return
        if "min_internal_temp_c" in criteria:
            for order_id in node["order_ids"]:
                checks[order_id].add(node["id"])
    for a in run.sourcing_plan_jsonb["allocations"]:
        if a["source"] != "OFFER":
            continue
        records = [
            r
            for r in run.receiving_traceability_refs_jsonb
            if r["allocation_id"] == a["allocation_id"]
        ]
        if sum(r["quantity_si"] for r in records if r["passed"]) < a["quantity_si"]:
            return
        for order_id in a["order_quantities"]:
            checks[order_id].update(r["receipt_node"] for r in records if r["passed"])
    rows = await db.scalars(
        select(ComplianceAssertion).where(
            ComplianceAssertion.run_graph_id == run.id, ComplianceAssertion.passed
        )
    )
    proofs = {r.run_node_id: r.proof_hash_sha256 for r in rows}
    if not proofs or any(not keys <= proofs.keys() for keys in checks.values()):
        return
    run.status, run.completed_at = "COMPLETED", datetime.now(UTC)
    revisions: dict[UUID, set[str]] = {}
    for order in run.source_orders_jsonb:
        revisions.setdefault(UUID(order["dag_revision_id"]), set()).update(
            checks[order["order_id"]]
        )
    for rev_id, keys in sorted(revisions.items()):
        revision = await db.get_one(DagRevision, rev_id, with_for_update=True)
        if revision.trust_tier == 1:
            await TrustService(db).promote_to_telemetry_proven(
                rev_id,
                run.id,
                digest(
                    {
                        "run_id": str(run.id),
                        "revision_id": str(rev_id),
                        "run_proofs": sorted(proofs.values()),
                        "order_proofs": sorted(proofs[k] for k in keys),
                    }
                ),
            )


def thermal_dependencies(graph: Json) -> dict[str, set[str]]:
    inputs: dict[str, set[str]] = {n["id"]: set() for n in graph["nodes"]}
    thermal = {
        n["id"]
        for n in graph["nodes"]
        if "min_internal_temp_c" in n.get("step", {}).get("exit_criteria", {})
    }
    for e in graph["edges"]:
        inputs[e["to_node_id"]].add(e["from_node_id"])
    ancestors: dict[str, set[str]] = {}
    for name in TopologicalSorter(inputs).static_order():
        ancestors[name] = set().union(
            *(ancestors[k] | ({k} if k in thermal else set()) for k in inputs[name])
        )
    return {k: v for k, v in ancestors.items() if k in thermal}


async def evaluate_cooks(db: AsyncSession, run: RunGraph, sample: Reading) -> None:
    # A reheat cannot use measurements from before the batch was cooked. When
    # buffered upstream proof arrives, reconsider stored downstream streams.
    graph = run.merged_graph_jsonb
    criteria = {n["id"]: n.get("step", {}).get("exit_criteria", {}) for n in graph["nodes"]}
    proofs = {
        r.run_node_id: datetime.fromisoformat(r.evidence_window_jsonb["end"])
        for r in await db.scalars(
            select(ComplianceAssertion).where(
                ComplianceAssertion.run_graph_id == run.id,
                ComplianceAssertion.assertion_type == "HACCP_COOK_TEMP",
                ComplianceAssertion.passed,
            )
        )
    }
    changed: set[str] = set()
    for name, parents in thermal_dependencies(graph).items():
        direct = name == sample.event.node_id
        if name in proofs or not (direct or changed.intersection(parents)):
            continue
        threshold = criteria[name]["min_internal_temp_c"]
        duration = criteria[name].get("hold_seconds", criteria[name].get("duration_seconds", 15))
        if (
            type(threshold) not in (int, float)
            or type(duration) not in (int, float)
            or not 0 <= duration <= 86400
        ):
            raise fail(422, "INVALID_THERMAL_CRITERIA")
        if direct and sample.event.value < threshold:
            db.add(
                assertion(
                    run,
                    name,
                    "HACCP_COOK_TEMP",
                    False,
                    {
                        "event_ids": [str(sample.event.telemetry_event_id)],
                        "samples": [sample.model_dump(mode="json")],
                        "min_internal_temp_c": threshold,
                        "hold_seconds": duration,
                    },
                )
            )
            continue
        if not parents <= proofs.keys():
            continue
        since = max((proofs[k] for k in parents), default=run.started_at)
        query = select(TelemetrySample).where(
            TelemetrySample.run_graph_id == run.id,
            TelemetrySample.run_node_id == name,
            TelemetrySample.sample_jsonb["measurement"].astext == "core",
        )
        if direct:
            since = max(
                since, sample.event.observed_at - timedelta(seconds=duration) - MAX_SAMPLE_GAP
            )
            query = query.where(
                TelemetrySample.sensor_id == sample.sensor_id,
                TelemetrySample.sample_jsonb["protocol"].astext == sample.protocol,
                TelemetrySample.ts <= sample.event.observed_at,
            )
        windows: dict[tuple[str, str], list[TelemetrySample]] = defaultdict(list)
        for row in await db.scalars(
            query.where(TelemetrySample.ts >= since).order_by(TelemetrySample.ts)
        ):
            window = windows[row.sensor_id, row.sample_jsonb["protocol"]]
            if window and row.ts - window[-1].ts > MAX_SAMPLE_GAP:
                window.clear()
            if row.sample_jsonb["event"]["value"] < threshold:
                window.clear()
                continue
            window.append(row)
            if (row.ts - window[0].ts).total_seconds() >= duration:
                db.add(
                    assertion(
                        run,
                        name,
                        "HACCP_COOK_TEMP",
                        True,
                        {
                            "start": window[0].ts.isoformat(),
                            "end": row.ts.isoformat(),
                            "min_internal_temp_c": threshold,
                            "hold_seconds": duration,
                            "max_sample_gap_seconds": MAX_SAMPLE_GAP.total_seconds(),
                            "samples": [r.sample_jsonb for r in window],
                            "event_ids": [str(r.id) for r in window],
                        },
                    )
                )
                proofs[name] = row.ts
                changed.add(name)
                break


async def ingest(db: AsyncSession, run: RunGraph, sample: Reading) -> Json:
    event = sample.event
    ts = event.observed_at.astimezone(UTC)
    data = sample.model_dump(mode="json")
    if sample.twin_id != run.twin_id or event.run_graph_id != f"lk:run:{run.id}":
        raise fail(422, "TELEMETRY_RUN_MISMATCH")
    if ts < run.started_at or ts > datetime.now(UTC) + timedelta(seconds=1):
        raise fail(409, "OUTSIDE_RUN_WINDOW")
    await db.execute(text("SELECT ensure_telemetry_month(:day)"), {"day": ts.date()})
    previous = await db.get(TelemetrySample, (event.telemetry_event_id, ts))
    if previous:
        if previous.sample_jsonb != data:
            raise fail(409, "EVENT_ID_REUSED")
        return {"status": run.status, "replayed": True}
    if run.status != "RUNNING" and (not run.completed_at or ts > run.completed_at):
        raise fail(409, "OUTSIDE_RUN_WINDOW")
    node = next((n for n in run.merged_graph_jsonb["nodes"] if n["id"] == event.node_id), None)
    if node is None or node["station_id"] != event.station_id or "step" not in node:
        raise fail(422, "INVALID_NODE_ASSIGNMENT")
    stream = select(TelemetrySample).where(
        TelemetrySample.run_graph_id == run.id,
        TelemetrySample.run_node_id == event.node_id,
        TelemetrySample.sensor_id == sample.sensor_id,
        TelemetrySample.sample_jsonb["measurement"].astext == sample.measurement,
        TelemetrySample.sample_jsonb["protocol"].astext == sample.protocol,
    )
    last = await db.scalar(stream.order_by(TelemetrySample.ts.desc()).limit(1))
    if last and ts <= last.ts:
        raise fail(409, "NON_MONOTONIC_SENSOR_TIME")
    db.add(
        TelemetrySample(
            id=event.telemetry_event_id,
            ts=ts,
            run_graph_id=run.id,
            twin_id=run.twin_id,
            run_node_id=event.node_id,
            sensor_id=sample.sensor_id,
            sample_jsonb=data,
        )
    )
    await db.flush()
    if sample.measurement == "core" and "min_internal_temp_c" in node["step"].get(
        "exit_criteria", {}
    ):
        await evaluate_cooks(db, run, sample)
    await finish_if_proven(db, run)
    # The transaction delivers the notification only after the sample and proofs commit.
    await db.execute(
        text("SELECT pg_notify(:channel,:event)"),
        {"channel": "lk_twin_" + run.twin_id.hex, "event": canonical_json(data)},
    )
    return {"status": run.status, "replayed": False}
