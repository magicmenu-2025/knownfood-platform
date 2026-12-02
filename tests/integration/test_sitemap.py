from datetime import UTC, datetime

from fastapi.testclient import TestClient

from packages.core.enums import ItemDomain, LicenseTier
from packages.core.models import CanonicalProduct, OffProduct
from services.api.dependencies import session
from services.api.main import create_app
from services.api.routers.sitemap import CACHE


def test_public_shards_and_manifest(db, db_engine):
    app = create_app(db_engine)
    app.dependency_overrides[session] = lambda: db
    client = TestClient(app)
    manifest = "/v1/sitemap/manifest?shard_size=2"

    def shard(i):
        return client.get(f"/v1/sitemap/shards/{i}?shard_size=2")

    assert client.get(manifest).json() == dict(
        total_products=0, total_shards=0, shard_size=2, last_modified=None
    )
    assert shard(0).status_code == 404
    stamp = datetime(2026, 1, 1, tzinfo=UTC)
    products = []
    for i in range(6):
        row = CanonicalProduct(
            slug=f"food-{i}",
            canonical_name=f"Food {i}",
            item_domain=ItemDomain.FOOD,
            status="draft" if i == 4 else "active",
            created_at=stamp,
            updated_at=stamp.replace(day=i + 1),
        )
        db.add(row)
        if i != 4:
            products.append(row)
    db.add(
        OffProduct(
            code="off-isolated",
            payload={"slug": "off-isolated"},
            source_url="https://example.org/off",
            retrieved_at=stamp,
            license_tier=LicenseTier.ODBL_SHARE_ALIKE_ISOLATED,
        )
    )
    db.flush()
    response = client.get(manifest)
    assert response.headers["cache-control"] == CACHE
    assert response.json() == dict(
        total_products=5, shard_size=2, total_shards=3, last_modified="2026-01-06T00:00:00Z"
    )
    result = []
    for i in range(3):
        page = shard(i)
        assert page.status_code == 200 and page.headers["cache-control"] == CACHE
        payload = page.json()
        assert payload == shard(i).json() and payload["shard_index"] == i
        assert payload["count"] == len(payload["items"]) == (1 if i == 2 else 2)
        result += [item["slug"] for item in payload["items"]]
    assert result == [p.slug for p in sorted(products, key=lambda p: p.id)]
    for i in (-1, 3, 10**20):
        assert shard(i).status_code == 404
    assert client.get("/v1/sitemap/manifest?shard_size=0").status_code == 422
    assert client.get("/v1/sitemap/manifest?shard_size=50001").status_code == 422
