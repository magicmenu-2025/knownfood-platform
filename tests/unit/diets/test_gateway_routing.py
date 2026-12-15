import asyncio

import httpx

from services.gateway import upstream


def test_diet_origin_only_receives_native_clinical_requests(monkeypatch):
    calls = []

    def record(request):
        calls.append(str(request.url))
        return httpx.Response(200)

    client = httpx.AsyncClient
    monkeypatch.setattr(
        upstream.httpx,
        "AsyncClient",
        lambda **kwargs: client(transport=httpx.MockTransport(record), **kwargs),
    )
    monkeypatch.setenv("DIET_API_ORIGIN", "https://clinical.example")
    monkeypatch.setitem(upstream.ORIGINS, "food", "https://food.example")
    monkeypatch.setitem(upstream.ORIGINS, "kitchen", "https://kitchen.example")
    for owner, method, path in (
        ("food", "GET", "/v1/diets"),
        ("food", "POST", "/v1/diets/resolve-stack"),
        ("kitchen", "GET", "/v1/diets"),
        ("food", "GET", "/v1/products"),
    ):
        asyncio.run(upstream.call(owner, method, path))
    assert calls == [
        "https://clinical.example/v1/diets",
        "https://clinical.example/v1/diets/resolve-stack",
        "https://kitchen.example/v1/diets",
        "https://food.example/v1/products",
    ]
