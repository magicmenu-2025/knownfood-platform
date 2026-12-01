from dataclasses import replace

import pytest
from sqlalchemy import func, select

from packages.core.enums import LicenseTier
from packages.core.models import (
    CanonicalProduct,
    EvidenceArtifact,
    PriceEstimate,
    ProductFormulation,
    RecallProduct,
)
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
