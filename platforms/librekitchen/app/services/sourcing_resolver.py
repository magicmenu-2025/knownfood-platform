from collections import defaultdict
from copy import deepcopy
from datetime import date, datetime, time, timedelta
from decimal import ROUND_CEILING, Decimal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import OpsClient
from app.db.models import Json, KitchenTwin, ReservationRequest, RunGraph
from app.services.dag_models import canonical_json
from app.services.dag_service import fail
from openfood_schemas.offer import OfferChannel, SupplierOfferV1


def compatible_lot(lot: Json, req: Json) -> bool:
    return (
        lot["concept_uri"] == req["concept_uri"]
        and lot["unit_si"] == req["unit_si"]
        and set(req["required_free_from_allergens"]) <= set(lot["certified_free_from"])
        and set(req["certifications"]) <= set(lot["certifications"])
        and set(req["dietary_laws"]) <= set(lot["dietary_laws"])
        and (
            not req["banned_additives"]
            or (
                lot["additives"] is not None
                and not set(req["banned_additives"]).intersection(lot["additives"])
            )
        )
        and (
            req["max_upf_score"] is None
            or lot["upf_score"] is not None
            and lot["upf_score"] <= req["max_upf_score"]
        )
    )


def compatible_offer(o: SupplierOfferV1, req: Json, geo: Json, now: datetime) -> bool:
    pack, av, quality = o.pack_spec, o.availability, o.safety_and_quality
    certs = {
        c.code
        for c in quality.certifications or []
        if not c.expires_on or c.expires_on >= now.date()
    }
    states = quality.allergen_states.model_dump(exclude_none=True)
    area = av.geo
    return (
        o.ingredient_concept_uri == req["concept_uri"]
        and pack.si_unit == req["unit_si"]
        and av.lead_time_minutes <= req["lead_time_budget_minutes"]
        and av.geo.country_code == geo["country_code"]
        and (not area.region_codes or geo["region_code"] in [r.root for r in area.region_codes])
        and (
            not area.postal_code_prefixes
            or any(geo["postal_code"].startswith(p.root) for p in area.postal_code_prefixes)
        )
        and (not av.available_from or av.available_from <= now)
        and (
            not av.available_until
            or now + timedelta(minutes=av.lead_time_minutes) <= av.available_until
        )
        and all(states.get(a) == "FREE_FROM" for a in req["required_free_from_allergens"])
        and set(req["certifications"]) <= certs
        and all("free-from-" + a.replace("_", "-") in certs for a in req["banned_additives"])
        and all(law.lower().replace("_", "-") in certs for law in req["dietary_laws"])
        and (
            req["max_upf_score"] is None
            or any(f"nova-{i}" in certs for i in range(1, req["max_upf_score"] + 1))
        )
        and (not req["is_reservation_jit"] or o.traceability_preview is not None)
    )


def allocate(allocations: list[Json], req: Json, quantity: Decimal, details: Json) -> None:
    by_order = req["by_order"]
    order_qty = {}
    remaining = quantity
    for order_id, required in by_order.items():
        take = min(required, remaining)
        if take:
            order_qty[order_id] = float(take)
            by_order[order_id] -= take
            remaining -= take
    allocations.append(
        {
            "allocation_id": f"allocation-{len(allocations) + 1}",
            "concept_uri": req["concept_uri"],
            "unit_si": req["unit_si"],
            "quantity_si": float(quantity),
            "order_quantities": order_qty,
            **details,
        }
    )


async def resolve_sourcing(
    twin: KitchenTwin, requirements: list[Json], client: OpsClient, now: datetime
) -> Json:
    lots = deepcopy(twin.inventory_jsonb)
    groups: dict[str, Json] = {}
    for req in requirements:
        criteria = {k: v for k, v in req.items() if k not in {"order_id", "quantity_si"}}
        group = groups.setdefault(canonical_json(criteria), {**criteria, "by_order": {}})
        group["by_order"][req["order_id"]] = Decimal(str(req["quantity_si"]))
    allocations: list[Json] = []
    gaps: list[Json] = []
    used_units: dict[UUID, int] = defaultdict(int)
    for req in sorted(
        groups.values(),
        key=lambda r: (-len(r["required_free_from_allergens"]), r["lead_time_budget_minutes"]),
    ):
        by_order: dict[str, Decimal] = req["by_order"]
        need = sum(by_order.values(), Decimal())

        for lot in lots:
            if not need or not compatible_lot(lot, req):
                continue
            available = Decimal(str(lot["quantity_si"]))
            take = min(available, need)
            if take:
                allocate(allocations, req, take, {"source": "INVENTORY", "lot_id": lot["lot_id"]})
                lot["quantity_si"] = float(available - take)
                need -= take
        if not need:
            continue
        offers = []
        for channel in OfferChannel:
            query = {
                "ingredient_concept_uri": req["concept_uri"],
                "si_unit": req["unit_si"],
                "channel_type": channel.value,
                "max_lead_time_minutes": req["lead_time_budget_minutes"],
                **{k: twin.geo_jsonb[k] for k in ("country_code", "region_code", "postal_code")},
            }
            response = await client.search_offers(query)
            for raw in response["results"]:
                offer = SupplierOfferV1.model_validate(raw)
                if offer.channel_type == channel and compatible_offer(
                    offer, req, twin.geo_jsonb, now
                ):
                    offers.append(offer)
        for offer in sorted(
            offers,
            key=lambda o: (
                o.pricing.normalized_price_per_si_unit_cents,
                o.availability.lead_time_minutes,
                str(o.offer_id),
            ),
        ):
            if not need:
                break
            pack = offer.pack_spec
            size = Decimal(str(pack.quantity_per_unit))
            if (
                req["is_reservation_jit"]
                and offer.channel_type == "BROADLINE_WHOLESALE"
                and (size * pack.moq_units > need * 4)
            ):
                continue
            available_units = offer.availability.available_units - used_units[offer.offer_id]
            if available_units < pack.moq_units:
                continue
            units = min(
                available_units,
                max(pack.moq_units, int((need / size).to_integral_value(rounding=ROUND_CEILING))),
            )
            take = min(need, units * size)
            used_units[offer.offer_id] += units
            preview = offer.traceability_preview
            allocate(
                allocations,
                req,
                take,
                {
                    "source": "OFFER",
                    "offer_id": str(offer.offer_id),
                    "channel_type": offer.channel_type,
                    "sku": offer.product_sku_uri,
                    "seller_id": offer.seller.seller_id,
                    "fulfillment_carrier_id": offer.fulfillment_carrier.fulfillment_carrier_id,
                    "delivery_fee_cents": offer.fulfillment_carrier.delivery_fee_cents,
                    "lead_time_minutes": offer.availability.lead_time_minutes,
                    "ordered_quantity_si": float(units * size),
                    "ordered_units": units,
                    "temperature_limit_c": offer.safety_and_quality.storage_temperature_max_c,
                    "cold_chain_capability": offer.fulfillment_carrier.cold_chain_capability,
                    "qr_payload": preview.model_dump(mode="json", exclude_none=True)
                    if preview
                    else None,
                },
            )
            need -= take
        if need:
            gaps.append(
                {
                    "concept_uri": req["concept_uri"],
                    "unit_si": req["unit_si"],
                    "quantity_si": float(need),
                    "order_ids": [k for k, v in by_order.items() if v],
                }
            )
    twin.inventory_jsonb = lots
    return {"allocations": allocations, "unresolved_gaps": gaps}


def prep_card(run: RunGraph, order_id: str) -> Json:
    order = next(o for o in run.source_orders_jsonb if o["order_id"] == order_id)
    return {
        "order_id": order_id,
        "run_graph_id": str(run.id),
        "allergen_zone": order["zone_id"],
        "required_free_from": order["allergens"],
        "swaps": order["swaps"],
        "iddsi_checks": order["iddsi_checks"],
        "adapted_steps": [n for n in run.merged_graph_jsonb["nodes"] if order_id in n["order_ids"]],
        "incoming": [
            {**a, "order_quantity_si": a["order_quantities"][order_id]}
            for a in run.sourcing_plan_jsonb["allocations"]
            if a["source"] == "OFFER" and order_id in a["order_quantities"]
        ],
        "unresolved_gaps": [
            g for g in run.sourcing_plan_jsonb["unresolved_gaps"] if order_id in g["order_ids"]
        ],
    }


async def build_consolidated_prep_window_batch(
    db: AsyncSession,
    twin_ids: list[UUID],
    actor_id: UUID,
    now: datetime,
    cutoff_local: str = "13:30",
    dispatch_local: str = "14:00",
    service_date: date | None = None,
) -> list[Json]:
    twins = {
        t.id: t
        for t in await db.scalars(
            select(KitchenTwin).where(
                KitchenTwin.id.in_(twin_ids), KitchenTwin.owner_id == actor_id
            )
        )
    }
    if set(twins) != set(twin_ids):
        raise fail(404, "TWIN_NOT_FOUND")
    reservations = await db.scalars(
        select(ReservationRequest)
        .where(ReservationRequest.twin_id.in_(twin_ids))
        .order_by(ReservationRequest.id)
        .with_for_update()
    )
    routes: dict[tuple[str, str, str], list[tuple[ReservationRequest, Json]]] = defaultdict(list)
    existing: dict[str, Json] = {}
    for r in reservations:
        geo = twins[r.twin_id].geo_jsonb
        tz = ZoneInfo(geo["time_zone"])
        day = service_date or now.astimezone(tz).date()
        cutoff = datetime.combine(day, time.fromisoformat(cutoff_local), tz)
        dispatch = datetime.combine(day, time.fromisoformat(dispatch_local), tz)
        if r.due_at.astimezone(tz).date() != day:
            continue
        if r.status == "CONSOLIDATED":
            existing.update({route["id"]: route for route in r.prep_card_jsonb["courier_routes"]})
            continue
        if (
            r.created_at > cutoff
            or now > dispatch
            or r.due_at < dispatch
            or r.prep_card_jsonb["unresolved_gaps"]
        ):
            continue
        for incoming in r.prep_card_jsonb["incoming"]:
            if r.created_at + timedelta(minutes=incoming["lead_time_minutes"]) > dispatch:
                break
        else:
            for incoming in r.prep_card_jsonb["incoming"]:
                routes[
                    geo["corridor"], dispatch.isoformat(), incoming["fulfillment_carrier_id"]
                ].append((r, incoming))
    for (corridor, departure, carrier), entries in routes.items():
        stops = sorted({str(r.twin_id) for r, _ in entries})
        total = max(a["delivery_fee_cents"] for _, a in entries)
        base, remainder = divmod(total, len(stops))
        route = {
            "id": str(uuid4()),
            "corridor": corridor,
            "dispatch_at": departure,
            "fulfillment_carrier_id": carrier,
            "delivery_fee_cents": total,
            "stops": [
                {
                    "twin_id": s,
                    "delivery_fee_cents": base + int(i < remainder),
                    "pickups": [
                        {
                            "reservation_ref": r.reservation_ref,
                            "seller_id": a["seller_id"],
                            "sku": a["sku"],
                            "quantity_si": a["order_quantity_si"],
                        }
                        for r, a in entries
                        if str(r.twin_id) == s
                    ],
                }
                for i, s in enumerate(stops)
            ],
        }
        # Before cutoff a batch is a preview. Membership freezes at the cutoff.
        route["finalized"] = now >= datetime.fromisoformat(departure).replace(
            hour=time.fromisoformat(cutoff_local).hour,
            minute=time.fromisoformat(cutoff_local).minute,
        )
        existing[route["id"]] = route
        if route["finalized"]:
            for r in {r for r, _ in entries}:
                r.status = "CONSOLIDATED"
                r.prep_card_jsonb = {
                    **r.prep_card_jsonb,
                    "courier_routes": [*r.prep_card_jsonb.get("courier_routes", []), route],
                }
    return list(existing.values())
