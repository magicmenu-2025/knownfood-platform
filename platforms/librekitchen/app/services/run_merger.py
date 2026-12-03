"""Merge equivalent material paths, then allocate every physical batch to a station."""

import math
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from graphlib import TopologicalSorter
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import OpsClient
from app.db.models import DagRevision, Json, KitchenTwin, RecipeDag, ReservationRequest, RunGraph
from app.services.capabilities import FEES, Order, required_capability
from app.services.dag_compiler import DagCompiler, sections
from app.services.dag_linter import ingredient_mass
from app.services.dag_models import Ingredient, canonical_json
from app.services.dag_service import fail
from app.services.sourcing_resolver import prep_card, resolve_sourcing
from app.services.token_service import scoped_snapshot
from openfood_schemas.ops import KitchenOpsV1


def flatten(graph: Json, prefix: str = "") -> tuple[dict[str, Json], list[Json]]:
    nodes = {}
    edges = [
        {**e, "from_node_id": prefix + e["from_node_id"], "to_node_id": prefix + e["to_node_id"]}
        for e in graph["edges"]
    ]
    for original in graph["nodes"]:
        node = original.copy()
        name = prefix + node["node_id"]
        nodes[name] = node
        if child := node.pop("expanded_graph", None):
            children, links = flatten(child, name + "/")
            nodes.update(children)
            edges.extend(links)
            for key, item in children.items():
                if item["type"] == "CONSUMPTION" and "/" not in key[len(name) + 1 :]:
                    edges.append({"type": "PRECEDES", "from_node_id": key, "to_node_id": name})
    return nodes, edges


class BatchPlanner:
    def __init__(self, twin: KitchenTwin, client: OpsClient) -> None:
        self.twin = twin
        self.client = client
        self.groups: dict[str, Json] = {}
        self.keys: dict[str, str] = {}

    async def add(self, order: Order, evaluation: Json, free_from: set[str]) -> str:
        zones = [
            z["zone_id"]
            for z in self.twin.zones_jsonb
            if (
                not free_from
                or z["allergen_isolated"]
                and free_from <= set(z["certified_free_from"])
            )
            and (
                not z["allergen_isolated"]
                or all(
                    evaluation["allergens"].get(a) == "FREE_FROM" for a in z["certified_free_from"]
                )
            )
        ]
        if not zones:
            raise fail(409, "NO_SAFE_ALLERGEN_ZONE")
        nodes, edges = flatten(evaluation["adapted_dag_json"])
        needed = {required_capability(n) for n in nodes.values()}
        for zone in zones:
            equipment = [e for e in self.twin.equipment_jsonb if e["zone_id"] == zone]
            if needed <= {c for e in equipment for c in e["capabilities"]}:
                break
        else:
            raise fail(409, "MISSING_KITCHEN_CAPABILITY")
        inputs: dict[str, list[Json]] = defaultdict(list)
        consumers: dict[str, set[str]] = defaultdict(set)
        for edge in edges:
            inputs[edge["to_node_id"]].append(edge)
            if edge.get("carries_mass", True):
                consumers[edge["from_node_id"]].add(edge["to_node_id"])
        topology = TopologicalSorter({k: {e["from_node_id"] for e in inputs[k]} for k in nodes})
        ids: dict[str, str] = {}
        output: dict[str, float] = {}
        for name in topology.static_order():
            node = nodes[name]
            kind = node["type"]
            deps = [{**e, "from_node_id": ids[e["from_node_id"]]} for e in inputs[name]]
            for e in deps:
                del e["to_node_id"]
            origins = {e["from_node_id"] for e in inputs[name] if e.get("carries_mass", True)}
            mass = sum(output[k] / len(consumers[k]) for k in origins)
            if kind == "INGREDIENT":
                concept = (
                    await self.client.get_ingredient_concept(node["concept_uri"])
                    if node["si_unit"] == "ml"
                    else None
                )
                grams = ingredient_mass(Ingredient.model_validate(node), concept)
                if grams is None:
                    raise fail(422, "MISSING_BATCH_MASS", node=name)
                mass = float(grams)
            output[name] = node.get("output_mass_g", mass * node.get("yield_factor", 1))
            capability = required_capability(node)
            station = next(e for e in equipment if capability in e["capabilities"])
            shape = {k: v for k, v in node.items() if k != "node_id"}
            for field in ("quantity", "servings", "output_mass_g"):
                if field in shape:
                    shape[field] /= order.servings
            terminal = kind == "CONSUMPTION" and "/" not in name
            identity = canonical_json(
                [
                    zone,
                    shape,
                    sorted(deps, key=canonical_json),
                    sorted(
                        (ids[k], output[k] / len(consumers[k]) / order.servings) for k in origins
                    ),
                    order.order_id if terminal else None,
                ]
            )
            if identity not in self.keys:
                key = f"batch-{len(self.groups) + 1}"
                self.keys[identity] = key
                self.groups[key] = {
                    "step": node.copy(),
                    "inputs": deps,
                    "station": station,
                    "zone_id": zone,
                    "orders": {},
                    "quantity": 0.0,
                    "output_g": 0.0,
                }
            key = ids[name] = self.keys[identity]
            group = self.groups[key]
            group["orders"][order.order_id] = group["orders"].get(order.order_id, 0) + mass
            group["servings"] = group.get("servings", 0) + node.get("servings", 0)
            group["quantity"] += node.get("quantity", 0)
            group["output_g"] += output[name]
            # Split each incoming material stream over its consuming branches.
            # WINDOW edges describing the same stream carry timing only.
            flows = group.setdefault("input_g", {})
            for edge in inputs[name]:
                origin = edge["from_node_id"]
                if origin in origins and edge.get("carries_mass", True):
                    edge_key = canonical_json(
                        {
                            k: (ids[origin] if k == "from_node_id" else v)
                            for k, v in edge.items()
                            if k != "to_node_id"
                        }
                    )
                    flows[edge_key] = flows.get(edge_key, 0) + output[origin] / len(
                        consumers[origin]
                    )
                    origins.remove(origin)
        return str(zone)

    def materialize(self, started: datetime) -> Json:
        nodes: list[Json] = []
        edges = []
        slots: dict[str, list[str]] = {}
        fork_inputs: dict[str, list[Json]] = {}
        assignments = []
        ends: dict[str, datetime] = {}
        lane_times: dict[str, list[datetime]] = {}
        for key, group in self.groups.items():
            station = group["station"]
            orders, step = group["orders"], group["step"]
            mass = sum(orders.values())
            count = max(1, math.ceil(mass / station["max_batch_mass_g"]))
            if count > 1024:
                raise fail(422, "BATCH_SLOT_LIMIT")
            slots[key] = []
            dependencies: list[Json] = []
            for edge in group["inputs"]:
                source = edge["from_node_id"]
                origins = slots[source]
                grams = group["input_g"].get(canonical_json(edge), 0)
                if set(self.groups[source]["orders"]) > set(orders):
                    fork = "fork-" + source
                    if source not in fork_inputs:
                        parent = self.groups[source]
                        nodes.append(
                            {
                                "id": fork,
                                "type": "LateStageForkNode",
                                "order_ids": list(parent["orders"]),
                                "zone_id": parent["zone_id"],
                                "station_id": parent["station"]["station_id"],
                            }
                        )
                        fork_inputs[source] = [
                            {
                                "type": "PRECEDES",
                                "from_node_id": origin,
                                "to_node_id": fork,
                                "mass_g": 0.0,
                            }
                            for origin in origins
                        ]
                        edges.extend(fork_inputs[source])
                        ends[fork] = max(ends[n] for n in origins)
                    for incoming in fork_inputs[source]:
                        incoming["mass_g"] += grams / len(origins)
                    origins = [fork]
                dependencies.extend(
                    {**edge, "from_node_id": origin, "mass_g": grams / len(origins) / count}
                    for origin in origins
                )
            try:
                ready = max(
                    (
                        ends[e["from_node_id"]] + timedelta(seconds=e.get("min_delay_seconds", 0))
                        for e in dependencies
                    ),
                    default=started,
                )
                deadline = min(
                    (
                        ends[e["from_node_id"]] + timedelta(seconds=e["max_delay_seconds"])
                        for e in dependencies
                        if e["type"] == "WINDOW"
                    ),
                    default=None,
                )
            except OverflowError as exc:
                raise fail(422, "UNSCHEDULABLE_TIME_WINDOW") from exc
            lanes = lane_times.setdefault(station["station_id"], [started] * station["capacity"])
            for i in range(count):
                slot = f"{key}-{i + 1}"
                slots[key].append(slot)
                scaled = step.copy()
                if "quantity" in scaled:
                    scaled["quantity"] = group["quantity"] / count
                if "output_mass_g" in scaled:
                    scaled["output_mass_g"] = group["output_g"] / count
                if "servings" in scaled:
                    scaled["servings"] = group["servings"] / count
                lane = min(range(len(lanes)), key=lanes.__getitem__)
                start = max(ready, lanes[lane])
                if deadline is not None and start > deadline:
                    raise fail(409, "MISSED_PROCESS_WINDOW")
                ends[slot] = lanes[lane] = start + timedelta(
                    seconds=step.get("duration_seconds", 1)
                )
                nodes.append(
                    {
                        "id": slot,
                        "type": "SharedBatchNode" if len(orders) > 1 else "BatchNode",
                        "step": scaled,
                        "mass_g": mass / count,
                        "order_ids": list(orders),
                        "mass_by_order_g": {k: v / count for k, v in orders.items()},
                        "zone_id": group["zone_id"],
                        "station_id": station["station_id"],
                    }
                )
                edges.extend({**edge, "to_node_id": slot} for edge in dependencies)
                assignments.append(
                    {
                        "node_id": slot,
                        "station_id": station["station_id"],
                        "planned_start": start.isoformat(),
                        "planned_end": ends[slot].isoformat(),
                    }
                )
        return {"nodes": nodes, "edges": edges, "assignments": assignments}


async def compile_run(
    db: AsyncSession,
    twin: KitchenTwin,
    orders: list[Order],
    client: OpsClient,
    secret: bytes,
    actor_id: UUID,
) -> RunGraph:
    now = datetime.now(UTC)
    run = RunGraph(
        id=uuid4(),
        twin_id=twin.id,
        started_at=now,
        status="RUNNING",
        receiving_traceability_refs_jsonb=[],
    )
    planner = BatchPlanner(twin, client)
    source = []
    reservations = []
    requirements = []
    for order in orders:
        token, rules = await scoped_snapshot(db, order.token, secret, actor_id)
        revision = await db.get(DagRevision, order.dag_revision_id)
        if revision is None:
            raise fail(404, "REVISION_NOT_FOUND")
        evaluation = await DagCompiler(db, client).evaluate_and_adapt(
            revision, rules, order.servings
        )
        if evaluation["status"] not in {"COMPLIANT", "ADAPTED_COMPLIANT"}:
            raise fail(422, evaluation["status"], order_id=order.order_id)
        zone = await planner.add(
            order, evaluation, {a.allergen.value for a in rules.allergies if a.cross_contact_zero}
        )
        zone_record = next(z for z in twin.zones_jsonb if z["zone_id"] == zone)
        zone_exclusions = (
            zone_record["certified_free_from"] if zone_record["allergen_isolated"] else []
        )
        budget = order.lead_time_budget_minutes
        if order.reservation:
            budget = min(budget, int((order.reservation.due_at - now).total_seconds() // 60))
            if budget < 0:
                raise fail(422, "RESERVATION_PAST_DUE")
        certs: dict[str, set[str]] = defaultdict(set)
        for _, part in sections(evaluation["adapted_dag_json"]):
            for n in part["nodes"]:
                if n["type"] == "INGREDIENT":
                    certs[n["concept_uri"]].update(n.get("required_certifications", []))
        for req in evaluation["sourcing_requirements"]:
            requirements.append(
                {
                    **req,
                    "required_free_from_allergens": sorted(
                        set(req["required_free_from_allergens"] + zone_exclusions)
                    ),
                    "order_id": order.order_id,
                    "certifications": sorted(certs[req["concept_uri"]]),
                    "max_upf_score": rules.max_upf_score,
                    "dietary_laws": sorted(rules.dietary_laws),
                    "lead_time_budget_minutes": budget,
                    "is_reservation_jit": bool(order.reservation),
                }
            )
        recipe_uri = await db.scalar(
            select(RecipeDag.canonical_uri).where(RecipeDag.id == revision.dag_id)
        )
        source.append(
            {
                "order_id": order.order_id,
                "dag_revision_id": str(revision.id),
                "recipe_uri": recipe_uri,
                "servings": order.servings,
                "zone_id": zone,
                "nutrients": {
                    k: v * order.servings for k, v in evaluation["nutrition_per_serving"].items()
                },
                "swaps": evaluation["applied_substitutions"],
                "iddsi_checks": evaluation["iddsi_modifications"],
                "allergens": [a.allergen.value for a in rules.allergies],
            }
        )
        if order.reservation:
            guest, restaurant = FEES[order.reservation.pricing_model]
            reservations.append(
                (
                    order,
                    ReservationRequest(
                        **order.reservation.model_dump(),
                        id=uuid4(),
                        twin_id=twin.id,
                        run_graph_id=run.id,
                        dag_revision_id=revision.id,
                        scoped_token_id=token.id,
                        servings=order.servings,
                        guest_sourcing_surcharge_cents=guest,
                        restaurant_fee_cents=restaurant,
                        status="PLANNED",
                    ),
                )
            )
    run.source_orders_jsonb = source
    run.merged_graph_jsonb = planner.materialize(now)
    run.sourcing_plan_jsonb = await resolve_sourcing(twin, requirements, client, now)
    db.add(run)
    await db.flush()
    for order, row in reservations:
        row.prep_card_jsonb = prep_card(run, order.order_id)
        db.add(row)
    await db.flush()
    return run


def run_view(run: RunGraph) -> Json:
    projections = []
    for order in run.source_orders_jsonb:
        assigned = {
            n["id"] for n in run.merged_graph_jsonb["nodes"] if order["order_id"] in n["order_ids"]
        }
        wire = {
            "type": "RUN_GRAPH",
            "run_graph_id": f"lk:run:{run.id}",
            "kitchen_twin_id": f"lk:twin:{run.twin_id}",
            "status": run.status,
            "recipe_uri": order["recipe_uri"],
            "recipe_revision_id": order["dag_revision_id"],
            "created_at": run.created_at.isoformat(),
            "assignments": [
                a for a in run.merged_graph_jsonb["assignments"] if a["node_id"] in assigned
            ],
        }
        KitchenOpsV1.model_validate(wire)
        projections.append(wire)
    return {
        "id": run.id,
        "twin_id": run.twin_id,
        "status": run.status,
        "orders": run.source_orders_jsonb,
        "merged_graph": run.merged_graph_jsonb,
        "sourcing_plan": run.sourcing_plan_jsonb,
        "receiving_traceability_refs": run.receiving_traceability_refs_jsonb,
        "ops_v1": projections,
    }
