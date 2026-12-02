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
    row = next(ingest(FIXTURES / "usda_cn.json"))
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


def test_checkpoint_resumes_across_batch_sizes_and_releases(db, tmp_path, monkeypatch):
    import json

    from services.pipelines.connectors.usda_fdc import ingest
    from services.pipelines.enrichment.batches import ingest_batches

    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    with db.begin():
        old_products = db.scalar(select(func.count()).select_from(CanonicalProduct))
        old_versions = db.scalar(select(func.count()).select_from(ProductFormulation))
    path = tmp_path / "foods.json"
    rows = [{"fdcId": 900 + i, "description": f"Product {i}"} for i in range(5)]
    path.write_text(json.dumps(rows))

    def interrupted():
        for i, row in enumerate(ingest(path)):
            if i == 3:
                raise RuntimeError("Spot stopped")
            yield row

    with pytest.raises(RuntimeError, match="Spot stopped"):
        ingest_batches(db, interrupted(), [], FIXTURE_DATE, 2)
    with db.begin():
        assert db.scalar(select(func.count()).select_from(CanonicalProduct)) == old_products + 2
    assert ingest_batches(db, ingest(path), [], FIXTURE_DATE, 3) == 5
    rows[-1]["ingredients"] = "Sesame"
    path.write_text(json.dumps(rows))
    assert ingest_batches(db, ingest(path), [], FIXTURE_DATE, 2) == 5
    with db.begin():
        assert db.scalar(select(func.count()).select_from(CanonicalProduct)) == old_products + 5
        assert db.scalar(select(func.count()).select_from(ProductFormulation)) == old_versions + 6


def test_duplicate_gtin_across_batch_and_replay(db, tmp_path, monkeypatch):
    import json

    from services.pipelines.connectors.usda_fdc import ingest
    from services.pipelines.enrichment.batches import ingest_batches

    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    path = tmp_path / "duplicate.json"
    first = {"fdcId": 990123, "description": "One product", "gtinUpc": "000000990123"}
    path.write_text(json.dumps([first, {**first, "ingredients": "Milk"}]))
    for size in (2, 1):
        assert ingest_batches(db, ingest(path), [], FIXTURE_DATE, size) == 2
    with db.begin():
        products = list(
            db.scalars(
                select(CanonicalProduct).where(CanonicalProduct.canonical_name == "One product")
            )
        )
        assert len(products) == 1
        versions = list(
            db.scalars(
                select(ProductFormulation)
                .where(ProductFormulation.product_id == products[0].id)
                .order_by(ProductFormulation.version_num)
            )
        )
        assert [(v.version_num, v.ingredient_statement_raw, v.is_current) for v in versions] == [
            (1, None, False),
            (2, "Milk", True),
        ]
