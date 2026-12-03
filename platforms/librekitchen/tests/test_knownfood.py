import json
from pathlib import Path

import httpx

from app.clients.knownfood import KnownFoodClient
from openfood_schemas.offer import SupplierOfferV1
from openfood_schemas.traceability import TraceabilityEventV1

FIXTURES = Path(__file__).parent / "fixtures"


async def test_m1_knownfood_auth_alignment():
    offer_payload = (FIXTURES / "offer.broadline.json").read_bytes()
    event_payload = (FIXTURES / "traceability.receiving.json").read_bytes()
    seen = []

    def knownfood(request):
        path = request.url.path
        seen.append((request.method, path, request.headers.get("X-API-Key")))
        if path == "/v1/offers":
            assert json.loads(request.content) == json.loads(offer_payload)
            return httpx.Response(201, content=offer_payload)
        if path == "/v1/traceability/events":
            assert json.loads(request.content) == json.loads(event_payload)
            return httpx.Response(201, content=event_payload)
        return httpx.Response(200, json={"results": []})

    client = KnownFoodClient(
        "https://knownfood.example", "secret", transport=httpx.MockTransport(knownfood)
    )
    try:
        await client.search_offers({})
        await client.create_offer(SupplierOfferV1.model_validate_json(offer_payload))
        await client.create_traceability_event(
            TraceabilityEventV1.model_validate_json(event_payload)
        )
        await client.get_traceability_lot("TL-C")
    finally:
        await client.aclose()
    assert seen == [
        ("POST", "/v1/offers/search", None),
        ("POST", "/v1/offers", "secret"),
        ("POST", "/v1/traceability/events", "secret"),
        ("GET", "/v1/traceability/lots/TL-C", "secret"),
    ]


async def test_concept_lookup_uses_installable_wire_contract():
    payload = (FIXTURES / "product.ingredient-concept.json").read_bytes()
    uri = json.loads(payload)["concept_uri"]

    def knownfood(request):
        assert request.method == "GET"
        assert request.url.path.startswith("/registry/")
        assert request.headers.get("X-API-Key") is None
        if request.url.path == f"/registry/{uri}":
            return httpx.Response(200, content=payload)
        return httpx.Response(404)

    client = KnownFoodClient(
        "https://knownfood.example",
        "secret",
        "/registry/{concept_uri}",
        transport=httpx.MockTransport(knownfood),
    )
    try:
        assert (await client.get_ingredient_concept(uri)).concept_uri == uri
        assert await client.get_ingredient_concept("kf:concept:missing") is None
    finally:
        await client.aclose()
