from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from packages.core.enums import ApiTier, LicenseTier
from packages.core.models import (
    ApiKey,
    ApiUsageEvent,
    CanonicalProduct,
    EvidenceArtifact,
    OffProduct,
)
from services.api.auth.meter import key_hash
from services.api.main import create_app
from services.pipelines.seed_local import seed

from .conftest import disposable_database, migrate


@pytest.fixture(scope="module")
def api_engine():
    with disposable_database() as url:
        migrate(url, "upgrade", "head")
        engine = create_engine(url)
        try:
            yield engine
        finally:
            engine.dispose()


@pytest.fixture(scope="module")
def client(api_engine):
    db_engine = api_engine
    with Session(db_engine) as db, db.begin():
        seed(db)
        for raw, tier, limit, rpm, reviewer in [
            ("rd", ApiTier.ENTERPRISE, 100, 100, "rd-fixture"),
            ("dev", ApiTier.DEV, 100, 100, None),
            ("quota", ApiTier.FREE, 2, 10, None),
            ("rate", ApiTier.FREE, 100, 1, None),
        ]:
            db.add(
                ApiKey(
                    key_hash=key_hash(raw),
                    prefix=raw,
                    tier=tier,
                    monthly_quota=limit,
                    rate_limit_rpm=rpm,
                    rd_reviewer_id=reviewer,
                )
            )
        db.add(
            OffProduct(
                code="098765432109",
                payload={"product_name": "Isolated fixture"},
                source_url="https://world.openfoodfacts.org/product/098765432109",
                retrieved_at=datetime.now(UTC),
                license_tier=LicenseTier.ODBL_SHARE_ALIKE_ISOLATED,
            )
        )
        product_id = db.scalar(
            select(CanonicalProduct.id).where(
                CanonicalProduct.canonical_name == "Half & Half Liquid Creamer 10.5%"
            )
        )
        source = EvidenceArtifact(
            source_system="synthetic_attestation",
            source_url="https://example.org/attestation",
            s3_raw_key="tests/affirmative-doc",
            retrieved_at=datetime.now(UTC),
            license_tier=LicenseTier.BRAND_CONTRIBUTED_COMMERCIAL,
            raw_excerpt_jsonb={
                "product_id": str(product_id),
                "attested_allergen": "sesame",
                "attested_state": "VERIFIED_FREE_FROM",
                "statement": "Verified no sesame in this lot.",
            },
            checksum="fixture-attestation",
        )
        db.add(source)
        db.flush()
        evidence_id = str(source.id)
    with TestClient(create_app(db_engine, odbl_engine=db_engine)) as test:
        yield test, evidence_id


def auth(key):
    return {"X-API-Key": key}


def test_scoped_reviewer_delegation(client):
    api, _ = client
    scope = {"scopes": ["rd:review"]}
    assert api.post("/v1/keys", json=scope).status_code == 403
    assert api.post("/v1/keys", json=scope, headers=auth("dev")).status_code == 403
    child = api.post("/v1/keys", json=scope, headers={"Authorization": "Bearer rd"})
    assert child.status_code == 201 and child.json()["scopes"] == ["rd:review"]
    headers = auth(child.json()["api_key"])
    assert api.get("/v1/keys/usage", headers=headers).json()["scopes"] == ["rd:review"]
    assert api.get("/v1/search", headers=headers).status_code == 403


def test_resolve_and_products(client):
    api, _ = client
    payload = {
        "items": [
            {"gtin": "012345678905"},
            {
                "brand": "GLNVW FRMS",
                "description": "CREAMER, HALF & HALF LIQ 10.5%",
                "pack_size": "12/1 QT",
            },
            {"brand": "GLNVW FRMS", "mfr_num": "hf-1201"},
            {"gtin": "000000000000"},
        ]
    }
    assert api.post("/v1/resolve/batch", json=payload).status_code == 401
    response = api.post("/v1/resolve/batch", json=payload, headers=auth("dev"))
    assert response.status_code == 200, response.text
    rows = response.json()["results"]
    retail, broadline, exact, _ = rows
    match, cream = retail["matches"][0], broadline["matches"][0]
    digital = api.get("/v1/gs1/01/00012345678905")
    assert digital.status_code == 200 and digital.json()["slug"] == match["pds"]["slug"]
    assert match["match_method"] == "exact_gtin"
    assert cream["match_method"] == "fuzzy_trgm" and cream["allergen_states"]["milk"] == "CONTAINS"
    assert cream["product_id"] == exact["matches"][0]["product_id"]
    assert exact["matches"][0]["match_method"] == "exact_mfr"
    assert rows[-1]["matches"] == []
    assert cream["pds"]["price_estimates"]
    assert api.get("/v1/products/" + cream["pds"]["slug"]).json()["id"] == cream["product_id"]
    assert api.get(f"/v1/products/{cream['product_id']}/graph").json()["evidence"]
    assert api.get(
        "/v1/recalls", params={"allergen": "milk", "product_id": match["product_id"]}
    ).json()["results"]
    assert api.get("/v1/recalls", params={"allergen": "sesame"}).json()["results"] == []
    assert (
        api.post(
            "/v1/resolve/batch", json={"items": [payload["items"][0]] * 101}, headers=auth("dev")
        ).status_code
        == 422
    )


def test_strict_search_and_review_audit(client):
    api, attestation = client
    response = api.get("/v1/search", params={"q": "creamer", "channel": "foodservice"})
    assert response.status_code == 200, response.text
    item = response.json()["results"][0]
    pid = item["id"]
    original = api.get(f"/v1/products/{pid}").json()["formulation"]

    def search(code, allow=False):
        return api.get(
            "/v1/search",
            params={"q": "creamer", "exclude_allergens": code, "allow_nii": str(allow)},
        ).json()

    assert search("sesame")["results"] == []
    assert search("eggs", True)["results"] == []
    assert search("sesame", True)["results"][0]["id"] == pid
    assert search("sesame", True)["allergen_filter"]["allow_nii"] is True
    payload = {
        "product_id": pid,
        "formulation_id": original["id"],
        "evidence_id": attestation,
        "allergen_code": "sesame",
        "state": "VERIFIED_FREE_FROM",
        "affirmative_evidence": True,
        "notes": "Reviewed affirmative brand documentation.",
    }
    assert api.post("/v1/reviews", json=payload, headers=auth("dev")).status_code == 403
    rejected = api.post(
        "/v1/reviews",
        json={**payload, "evidence_id": original["allergen_assessments"][0]["evidence_id"]},
        headers=auth("rd"),
    )
    assert rejected.status_code == 422, rejected.text
    response = api.post("/v1/reviews", json=payload, headers=auth("rd"))
    assert response.status_code == 201, response.text
    decision = response.json()
    assert decision["reviewer_id"] == "rd-fixture"
    assert decision["changes"]["allergen"]["before"]["state"] == "NOT_INTENTIONALLY_INCLUDED"
    assert decision["changes"]["allergen"]["after"]["verification_tier"] == "rd_reviewed"
    assert search("sesame")["results"][0]["id"] == pid
    assert api.post("/v1/reviews", json=payload, headers=auth("rd")).status_code == 409
    history = api.get(f"/v1/products/{pid}/versions").json()["versions"]
    assert [row["id"] for row in history] == [decision["resulting_formulation_id"], original["id"]]
    assert (
        api.get(f"/v1/products/{pid}/reviews", headers=auth("rd")).json()["results"][0]["id"]
        == decision["id"]
    )


def test_quota_rate_and_key_issuance(client, api_engine):
    api, _ = client
    for key, reason in [("quota", "Monthly quota exceeded"), ("rate", "Rate limit exceeded")]:
        assert api.get("/v1/search", headers=auth(key)).status_code == 200
        response = api.get("/v1/search", headers=auth(key))
        assert response.status_code == 429 and response.json()["detail"] == reason
        assert response.headers["Retry-After"]
        assert api.get("/v1/keys/usage", headers=auth(key)).json()["used"] == 2
    issued = api.post("/v1/keys")
    assert issued.status_code == 201 and issued.headers["Cache-Control"] == "private, no-store"
    raw = issued.json()["api_key"]
    assert issued.json()["monthly_quota"] == 500
    assert issued.json()["rate_limit_rpm"] == 10
    headers = {"X-API-Key": raw}
    batch = {"items": [{"gtin": "012345678905"}] * 6}
    assert api.post("/v1/resolve/batch", headers=headers, json=batch).status_code == 422
    batch["items"].pop()
    assert api.post("/v1/resolve/batch", headers=headers, json=batch).status_code == 200
    assert api.get("/v1/keys/usage", headers=headers).json()["used"] == 5
    for _ in range(9):
        assert api.post("/v1/resolve/batch", headers=headers, json=batch).status_code == 200
    daily = api.get("/v1/stats", headers=headers)
    assert daily.status_code == 429 and daily.json()["detail"] == "Daily quota exceeded"
    assert api.get("/v1/keys/usage", headers=headers).json()["used"] == 50
    with Session(api_engine) as db:
        assert db.scalar(select(ApiKey).where(ApiKey.key_hash == raw)) is None
        assert db.scalar(select(ApiKey).where(ApiKey.key_hash == key_hash(raw))) is not None
        assert (
            db.scalar(
                select(func.count())
                .select_from(ApiUsageEvent)
                .where(ApiUsageEvent.status_code == 200)
            )
            >= 2
        )


def test_odbl_and_public_metadata(client):
    api, _ = client
    assert api.get("/health").json() == {"status": "ok"}
    assert api.get("/openapi.json").json()["openapi"].startswith("3.1.")
    params = {"q": "Isolated fixture"}
    assert api.get("/v1/search", params=params).json()["odbl_fallback"] == []
    params["include_odbl_fallback"] = "true"
    response = api.get("/v1/search", params=params)
    assert response.status_code == 200, response.text
    assert response.json()["odbl_fallback"][0]["license"] == "ODbL-1.0"
    assert response.headers["X-Data-License"] == "ODbL-1.0"
    assert api.get("/v1/search", params=params, headers=auth("dev")).status_code == 403
    response = api.get("/v1/search", params={**params, "exclude_allergens": "milk"})
    assert not response.json()["odbl_fallback"] and "X-Data-License" not in response.headers


def test_nutrition_review_persists_through_unchanged_replay(client, api_engine):
    api, _ = client
    result = api.get("/v1/search", params={"q": "Sliced American Cheese"}).json()["results"][0]
    path = f"/v1/products/{result['id']}"
    original = api.get(path).json()["formulation"]
    (flag,) = original["nutrition_jsonb"]["anomaly_flags"]
    data = {
        "product_id": result["id"],
        "formulation_id": original["id"],
        "evidence_id": original["source_evidence_id"],
        "clear_nutrition_flags": [flag],
        "notes": "Reviewed source label and cleared flag.",
    }
    response = api.post("/v1/reviews", json=data, headers=auth("rd"))
    assert response.status_code == 201, response.text
    with Session(api_engine) as db, db.begin():
        assert seed(db) == (10, 0)
    current = api.get(path).json()["formulation"]
    assert current["id"] == response.json()["resulting_formulation_id"]
    assert current["anomaly_flags"] == current["nutrition_jsonb"]["anomaly_flags"] == []
    assert original["content_hash"] != current["content_hash"]
    assert original["nutrition_jsonb"]["per_serving"] == current["nutrition_jsonb"]["per_serving"]
