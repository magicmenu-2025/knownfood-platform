import json
import tracemalloc
from datetime import date
from zipfile import ZIP_DEFLATED, ZipFile

from sqlalchemy import func, select

from packages.core.models import CanonicalProduct, EvidenceArtifact, ProductFormulation
from services.pipelines.connectors import usda_fdc
from services.pipelines.enrichment.batches import ingest_batches


def test_5000_products_stream_and_replay(db, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    source = tmp_path / "release.zip"
    with ZipFile(source, "w", ZIP_DEFLATED) as bundle, bundle.open("foods.json", "w") as member:
        member.write(b'{"BrandedFoods":[')
        for i in range(5000):
            row = dict(
                fdcId=i + 1,
                description=f"Test food {i}",
                gtinUpc=f"{i:012}",
                brandName="Fixture Brand",
                packageWeight="1 LB",
                # The inflated release is larger than the test's entire heap budget.
                sourceNote="x" * 24576,
            )
            member.write((b"," if i else b"") + json.dumps(row).encode())
        member.write(b"]}")
    with ZipFile(source) as bundle:
        assert bundle.getinfo("foods.json").file_size > 100 * 1024**2
    with db.begin():
        before = {
            t: db.scalar(select(func.count()).select_from(t))
            for t in (CanonicalProduct, ProductFormulation, EvidenceArtifact)
        }
    for expected in (5000, 0):
        tracemalloc.start()
        try:
            assert ingest_batches(db, usda_fdc.ingest(source), [], date.today(), 500) == 5000
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        assert peak < 100 * 1024**2
        events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert [e["processed"] for e in events] == list(range(500, 5001, 500))
        assert sum(e["new_formulation_versions"] for e in events) == expected
        assert sum(e["inserted"] for e in events) == expected
        assert sum(e["unchanged_skipped"] for e in events) == 5000 - expected
        with capsys.disabled():
            print(
                f"\n5000 records: {expected} new versions, peak traced heap {peak / 1024**2:.1f} MiB",
                flush=True,
            )
        with db.begin():
            for table in (CanonicalProduct, ProductFormulation, EvidenceArtifact):
                assert db.scalar(select(func.count()).select_from(table)) == before[table] + 5000
