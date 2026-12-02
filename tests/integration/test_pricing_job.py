import io
import json
from datetime import date

import httpx
import pytest
from sqlalchemy import func, select

from packages.core.models import CanonicalProduct, EvidenceArtifact, PriceEstimate
from services.pipelines.connectors import pricing_indices
from services.pipelines.connectors.source import SourceHTTPError
from services.pipelines.enrichment.reprice import reprice_all
from services.pipelines.pricing_job import LATEST, PriceFeed, refresh, snapshot
from services.pipelines.seed_local import FIXTURES, seed


class SilverBucket:
    def __init__(self, rows):
        self.payload = json.dumps([r.model_dump(mode="json") for r in rows]).encode()
        self.writes = 0

    def get_object(self, Bucket, Key):
        assert Key == LATEST
        return {"Body": io.BytesIO(self.payload), "ETag": str(self.writes)}

    def put_object(self, Bucket, Key, Body, ContentType, IfMatch):
        assert Key == LATEST and ContentType == "application/json" and IfMatch == str(self.writes)
        self.writes += 1
        self.payload = Body


@pytest.mark.parametrize(
    "error", [SourceHTTPError(503, "api.bls.gov"), httpx.ReadTimeout("timeout")]
)
def test_partial_refresh_retains_previous_prices_and_reprices(
    db, tmp_path, monkeypatch, error, capsys
):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    today = date(2026, 2, 1)
    with db.begin():
        seed(db)
    source, baselines = pricing_indices.ingest(FIXTURES / "pricing.json")
    stale = baselines[0].model_copy(update={"source": "BLS", "series": "old-series"})
    fresh = baselines[-1].model_copy(
        update={"source": "BLS", "series": "new-series", "as_of_date": today}
    )

    def government(baseline, **kwargs):
        if baseline.series == stale.series:
            raise error
        return source, fresh

    monkeypatch.setattr(pricing_indices, "refresh_bls", government)
    store = SilverBucket([stale])
    feeds = [PriceFeed(url="https://api.bls.gov", baseline=b) for b in [stale, fresh]]
    refresh(db, store, "silver", feeds, [], today)
    assert "pricing_feed_unavailable" in capsys.readouterr().out
    assert snapshot(store, "silver")[0] == [stale, fresh] and store.writes == 1
    with db.begin():
        assert (
            db.scalar(
                select(func.count())
                .select_from(PriceEstimate)
                .where(PriceEstimate.as_of_date == today)
            )
            > 0
        )
        assert db.scalar(
            select(EvidenceArtifact.id).where(
                EvidenceArtifact.raw_excerpt_jsonb["series"].astext == "new-series"
            )
        )
        db.query(CanonicalProduct).filter(
            CanonicalProduct.status == "active",
            CanonicalProduct.canonical_name == "Half & Half Liquid Creamer 10.5%",
        ).update({"status": "retired"})
    refresh(db, store, "silver", feeds[:1], [], today)
    assert store.writes == 1
    tomorrow = date(2026, 2, 2)
    assert reprice_all(db, [stale, fresh], tomorrow, batch_size=2) > 0
    assert reprice_all(db, [stale, fresh], tomorrow, batch_size=3) == 0
    with db.begin():
        assert (
            db.scalar(
                select(func.count())
                .select_from(PriceEstimate)
                .join(CanonicalProduct)
                .where(CanonicalProduct.status == "retired", PriceEstimate.as_of_date == tomorrow)
            )
            == 0
        )
