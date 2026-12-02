from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import array, insert
from sqlalchemy.orm import Session

from packages.core.models import SupplierOffer, TraceabilityEvent
from packages.core.models.base import JSONDict
from packages.core.schemas.supply import OfferSearch, SupplierOfferV1, TraceabilityEventV1

WriteResult = Literal["created", "replayed", "conflict"]


def _store(
    db: Session, model: type[SupplierOffer] | type[TraceabilityEvent], values: JSONDict
) -> WriteResult:
    statement = insert(model).values(values).on_conflict_do_nothing(index_elements=[model.id])
    created_id = db.scalar(statement.returning(model.id))
    if created_id is not None:
        return "created"
    saved = db.scalar(select(model.payload_jsonb).where(model.id == values["id"]))
    return "replayed" if saved == values["payload_jsonb"] else "conflict"


def _timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.upper())


def store_offer(db: Session, offer: SupplierOfferV1) -> WriteResult:
    payload = offer.root
    pack = payload["pack_spec"]
    price = payload["pricing"]
    availability = payload["availability"]
    return _store(
        db,
        SupplierOffer,
        {
            "id": UUID(payload["offer_id"]),
            "product_sku_uri": payload["product_sku_uri"],
            "ingredient_concept_uri": payload["ingredient_concept_uri"],
            "seller_id": payload["seller"]["seller_id"],
            "fulfillment_carrier_id": payload["fulfillment_carrier"]["fulfillment_carrier_id"],
            "channel_type": payload["channel_type"],
            "si_unit": pack["si_unit"],
            "quantity_per_unit": Decimal(str(pack["quantity_per_unit"])),
            "moq_units": pack["moq_units"],
            "lead_time_minutes": availability["lead_time_minutes"],
            "available_units": availability["available_units"],
            **{
                boundary: _timestamp(availability[boundary])
                for boundary in ("available_from", "available_until")
                if boundary in availability
            },
            "unit_price_cents": price["unit_price_cents"],
            "normalized_price_per_si_unit_cents": Decimal(
                str(price["normalized_price_per_si_unit_cents"])
            ),
            "allergen_states_jsonb": payload["safety_and_quality"]["allergen_states"],
            "payload_jsonb": payload,
        },
    )


def store_traceability_event(db: Session, event: TraceabilityEventV1) -> WriteResult:
    payload = event.root
    return _store(
        db,
        TraceabilityEvent,
        {
            "id": UUID(payload["event_id"]),
            "traceability_lot_code": payload["traceability_lot_code"],
            "tlc_source_uri": payload["tlc_source"]["uri"],
            "product_sku_uri": payload["product_sku_uri"],
            "event_type": payload["event_type"],
            "event_time": _timestamp(payload["event_time"]),
            "seller_id": payload["seller_id"],
            "fulfillment_carrier_id": payload["fulfillment_carrier_id"],
            "proof_hash_sha256": payload["proof_hash_sha256"],
            "payload_jsonb": payload,
        },
    )


def search_offers(db: Session, query: OfferSearch) -> list[JSONDict]:
    selection = select(SupplierOffer.payload_jsonb)
    equal_filters = (
        (SupplierOffer.product_sku_uri, query.product_sku_uri),
        (SupplierOffer.ingredient_concept_uri, query.ingredient_concept_uri),
        (SupplierOffer.channel_type, query.channel_type),
        (SupplierOffer.seller_id, query.seller_id),
        (SupplierOffer.fulfillment_carrier_id, query.fulfillment_carrier_id),
        (SupplierOffer.si_unit, query.si_unit),
    )
    selection = selection.where(
        *(field == value for field, value in equal_filters if value is not None)
    )
    if query.order_units is not None:
        selection = selection.where(
            SupplierOffer.moq_units <= query.order_units,
            SupplierOffer.available_units >= query.order_units,
        )
    if query.max_lead_time_minutes is not None:
        selection = selection.where(SupplierOffer.lead_time_minutes <= query.max_lead_time_minutes)
    if query.available_at is not None:
        selection = selection.where(
            or_(
                SupplierOffer.available_from.is_(None),
                SupplierOffer.available_from <= query.available_at,
            ),
            or_(
                SupplierOffer.available_until.is_(None),
                SupplierOffer.available_until >= query.available_at,
            ),
        )
    geo = SupplierOffer.payload_jsonb["availability"]["geo"]
    if query.country_code is not None:
        selection = selection.where(geo["country_code"].astext == query.country_code)
    if query.region_code is not None:
        selection = selection.where(
            geo["country_code"].astext == query.region_code[:2],
            or_(~geo.has_key("region_codes"), geo["region_codes"].contains([query.region_code])),
        )
    if query.postal_code is not None:
        prefixes = [query.postal_code[:size] for size in range(1, len(query.postal_code) + 1)]
        selection = selection.where(
            or_(
                ~geo.has_key("postal_code_prefixes"),
                geo["postal_code_prefixes"].has_any(array(prefixes)),
            ),
        )
    selection = selection.order_by(
        SupplierOffer.si_unit, SupplierOffer.normalized_price_per_si_unit_cents, SupplierOffer.id
    ).limit(query.limit)
    return list(db.scalars(selection))


def lot_events(db: Session, tlc: str, source_uri: str | None) -> list[JSONDict]:
    selection = select(TraceabilityEvent.payload_jsonb).where(
        TraceabilityEvent.traceability_lot_code == tlc
    )
    if source_uri is not None:
        selection = selection.where(TraceabilityEvent.tlc_source_uri == source_uri)
    return list(db.scalars(selection.order_by(TraceabilityEvent.event_time, TraceabilityEvent.id)))
