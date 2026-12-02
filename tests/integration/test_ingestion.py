from dataclasses import replace

import pytest
from sqlalchemy import func, select

from packages.core.enums import LicenseTier
from packages.core.models import (
    CanonicalProduct,
    EvidenceArtifact,
    PriceEstimate,
    ProductFormulation,
    RecallEvent,
    RecallProduct,
)
from packages.core.schemas.catalog import RecallDTO
from services.api.routers.recalls import recalls
from services.pipelines.connectors import openfda_recalls
from services.pipelines.connectors.usda_cn import ingest
from services.pipelines.enrichment.publish_gold import publish_gold
from services.pipelines.seed_local import FIXTURE_DATE, FIXTURES, seed


def test_seed_and_reformulation(db, monkeypatch, tmp_path):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path))
    initial_products = db.scalar(select(func.count()).select_from(CanonicalProduct))
    assert seed(db) == (10, 10)
    tables = (CanonicalProduct, EvidenceArtifact, PriceEstimate, ProductFormulation, RecallProduct)
    counts = [db.scalar(select(func.count()).select_from(table)) for table in tables]
    assert counts[0] == initial_products + 10 and counts[-1] == 1
    assert seed(db) == (10, 0)
    assert [db.scalar(select(func.count()).select_from(table)) for table in tables] == counts
    assert list(tmp_path.rglob("*.json"))
    row = ingest(FIXTURES / "usda_cn.json")[0]
    pid, changed = publish_gold(db, replace(row, ingredients="Milk, Cream, Salt"), [], FIXTURE_DATE)
    assert changed
    versions = list(
        db.scalars(
            select(ProductFormulation)
            .where(ProductFormulation.product_id == pid)
            .order_by(ProductFormulation.version_num)
        )
    )
    assert [f.is_current for f in versions] == [False, True]
    assert versions[0].effective_to == versions[1].effective_from
    with pytest.raises(ValueError, match="ODbL"):
        publish_gold(
            db,
            replace(
                row,
                evidence=replace(row.evidence, license_tier=LicenseTier.ODBL_SHARE_ALIKE_ISOLATED),
            ),
            [],
            FIXTURE_DATE,
        )


def test_pending_recalls_replay_and_number_assignment(db, monkeypatch, tmp_path):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path))
    seed(db)
    source = openfda_recalls.ingest(FIXTURES / "recalls.json")[0]
    row = {**source.row, "event_id": "100345", "recall_number": "", "code_info": "lot A"}
    pending = replace(source, row=row)
    openfda_recalls.publish(db, pending)
    record = db.scalars(
        select(RecallEvent).where(RecallEvent.raw_record["event_id"].astext == "100345")
    ).one()
    original_id = record.id
    # Existing releases stored one blank key. It must be readable before replay.
    record.source_reference = ""
    db.flush()
    item = next(r for r in recalls(db)["results"] if r["id"] == original_id)
    assert item["recall_number"] is None and item["fda_event_id"] == "100345"
    openfda_recalls.publish(db, pending)
    openfda_recalls.publish(db, replace(source, row={**row, "code_info": "lot B"}))
    openfda_recalls.publish(db, replace(source, row={**row, "recall_number": "F-TEST-002"}))
    openfda_recalls.publish(db, pending)
    records = list(
        db.scalars(select(RecallEvent).where(RecallEvent.raw_record["event_id"].astext == "100345"))
    )
    assert len(records) == 2
    assert (
        record.id == original_id and RecallDTO.model_validate(record).recall_number == "F-TEST-002"
    )
    assert db.scalar(select(RecallProduct.product_id).where(RecallProduct.recall_id == original_id))
    other = next(r for r in records if r.id != original_id)
    assert other.recall_number is None and other.raw_record["code_info"] == "lot B"
