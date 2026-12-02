import hashlib
import json
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from packages.core.enums import ApiTier
from packages.core.models import ApiKey, SupplierOffer, TraceabilityEvent
from scripts.seed_offers_demo import DEMO_DIR, seed_offers
from services.api.auth.meter import key_hash
from services.api.main import create_app

ROOT = Path(__file__).resolve().parents[2]
TRACEABILITY = ROOT / "tests/fixtures/openfood_traceability"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client(db_engine):
    raw = str(uuid4())
    with Session(db_engine) as db, db.begin():
        assert seed_offers(db) == 3
        assert seed_offers(db) == 0
        db.add(
            ApiKey(
                key_hash=key_hash(raw),
                prefix=raw[:12],
                tier=ApiTier.ENTERPRISE,
                monthly_quota=100,
                rate_limit_rpm=100,
            )
        )
    with TestClient(create_app(db_engine)) as api:
        yield api, {"X-API-Key": raw}


def test_health_and_openapi(client):
    api, _ = client
    for path in ("/health", "/healthz"):
        assert api.get(path).json() == {"status": "ok"}
    spec = api.get("/openapi.json").json()
    assert spec["components"]["schemas"]["SupplierOfferV1"]["additionalProperties"] is False
    event = spec["components"]["schemas"]["TraceabilityEventV1"]
    assert "allOf" in event and "immediate_previous_source" in event["properties"]


def test_offer_search_filters_three_seeded_channels(client):
    api, _ = client
    url = "/v1/offers/search"
    payload = {
        "product_sku_uri": "kf:sku:demo-romaine",
        "region_code": "US-CO",
        "postal_code": "80210",
    }
    response = api.post(url, json=payload)
    assert response.status_code == 200, response.text
    assert [row["channel_type"] for row in response.json()["results"]] == [
        "BROADLINE_WHOLESALE",
        "LOCAL_PRODUCER_LOT",
        "RETAIL_SINGLE_UNIT",
    ]
    response = api.post(url, json={**payload, "order_units": 1, "max_lead_time_minutes": 30})
    assert [row["seller"]["seller_id"] for row in response.json()["results"]] == [
        "demo-south-denver-grocer",
    ]
    response = api.post(url, json={**payload, "postal_code": "80501"})
    assert [row["channel_type"] for row in response.json()["results"]] == [
        "BROADLINE_WHOLESALE",
        "LOCAL_PRODUCER_LOT",
    ]
    assert api.post(url, json={**payload, "country_code": "CA"}).json()["results"] == []
    assert api.post(url, json={**payload, "limit": 101}).status_code == 422


def test_offer_write_unbundling_and_retry(client, db_engine):
    api, auth = client
    url = "/v1/offers"
    payload = load(DEMO_DIR / "south-denver-retail.json")
    payload.update(offer_id=str(uuid4()), product_sku_uri="kf:sku:demo-one-hour-test")
    payload["availability"].update(
        available_from="2026-07-18T12:00:00-06:00",
        available_until="2026-07-18T13:00:00-06:00",
    )

    assert api.post(url, json=payload).status_code == 401
    public_key = api.post("/v1/keys").json()["api_key"]
    assert api.post(url, json=payload, headers={"X-API-Key": public_key}).status_code == 403
    no_carrier = {key: value for key, value in payload.items() if key != "fulfillment_carrier"}
    assert api.post(url, json=no_carrier, headers=auth).status_code == 422
    response = api.post(url, json=payload, headers=auth)
    assert response.status_code == 201, response.text
    assert response.json() == payload
    assert api.post(url, json=payload, headers=auth).status_code == 200
    assert (
        api.post(
            url, json={**payload, "channel_type": "LOCAL_PRODUCER_LOT"}, headers=auth
        ).status_code
        == 409
    )
    with Session(db_engine) as db:
        row = db.get(SupplierOffer, UUID(payload["offer_id"]))
        assert (row.seller_id, row.fulfillment_carrier_id) == (
            "demo-south-denver-grocer",
            "demo-store-pickup",
        )
        assert row.moq_units == 1
        assert row.lead_time_minutes == 20
        assert row.unit_price_cents == 560
        assert row.normalized_price_per_si_unit_cents == Decimal("1.4")
        assert row.allergen_states_jsonb == {"peanuts": "UNKNOWN", "sesame": "UNKNOWN"}

    for available_at, expected in [("18:30:00", [payload]), ("19:01:00", [])]:
        found = api.post(
            "/v1/offers/search",
            json={
                "product_sku_uri": payload["product_sku_uri"],
                "available_at": f"2026-07-18T{available_at}Z",
            },
        )
        assert found.json()["results"] == expected


def test_traceability_conditions_lot_lookup_and_indexing(client, db_engine):
    api, auth = client
    url = "/v1/traceability/events"
    receiving = load(TRACEABILITY / "receiving.json")
    transformation = load(TRACEABILITY / "transformation.json")
    lot = receiving["traceability_lot_code"]
    lot_url = f"/v1/traceability/lots/{lot}"
    for payload, field in [
        (receiving, "immediate_previous_source"),
        ({**receiving, "event_type": "SHIPPING"}, "immediate_subsequent_recipient"),
        (transformation, "transformation_inputs"),
    ]:
        invalid = {key: value for key, value in payload.items() if key != field}
        response = api.post(url, json=invalid, headers=auth)
        assert response.status_code == 422, response.text
        assert field in response.text

    empty_inputs = {**transformation, "transformation_inputs": []}
    assert api.post(url, json=empty_inputs, headers=auth).status_code == 422
    assert api.get(lot_url, headers=auth).status_code == 404
    shipping = {
        **{
            key: value
            for key, value in receiving.items()
            if key not in {"immediate_previous_source", "epcis_document_jsonld"}
        },
        "event_id": str(uuid4()),
        "event_type": "SHIPPING",
        "event_time": "2026-07-18T16:00:00Z",
        "immediate_subsequent_recipient": receiving["event_location"],
    }
    for payload in (receiving, transformation, shipping):
        response = api.post(url, json=payload, headers=auth)
        assert response.status_code == 201, response.text
        assert response.json() == payload
    assert api.post(url, json=receiving, headers=auth).status_code == 200
    assert api.post(url, json={**receiving, "custody_temp_c": 6}, headers=auth).status_code == 409
    assert api.get(lot_url).status_code == 401
    response = api.get(
        lot_url, headers=auth, params={"tlc_source_uri": receiving["tlc_source"]["uri"]}
    )
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.json() == {"traceability_lot_code": lot, "events": [shipping, receiving]}
    assert (
        api.get(lot_url, headers=auth, params={"tlc_source_uri": "urn:missing"}).status_code == 404
    )
    output_lot = transformation["traceability_lot_code"]
    assert api.get(f"/v1/traceability/lots/{output_lot}", headers=auth).json()["events"] == [
        transformation
    ]

    indexes = inspect(db_engine).get_indexes("traceability_events", schema="canonical_core")
    assert {tuple(index["column_names"]) for index in indexes} >= {
        ("traceability_lot_code", "event_time"),
        ("product_sku_uri",),
        ("event_time",),
    }
    with Session(db_engine) as db, pytest.raises(IntegrityError, match="append-only"):
        db.execute(
            update(TraceabilityEvent)
            .where(TraceabilityEvent.id == UUID(receiving["event_id"]))
            .values(proof_hash_sha256="f" * 64)
        )


def test_openfood_contract_snapshot_matches_manifest():
    manifest = load(ROOT / "packages/core/schemas/openfood_v1/snapshot.json")
    assert manifest["upstream"] == "https://github.com/dusty-dequine/openfood-schemas"
    assert len(manifest["commit"]) == 40
    assert len(manifest["sha256"]) == 7
    for filename, expected in manifest["sha256"].items():
        assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected
