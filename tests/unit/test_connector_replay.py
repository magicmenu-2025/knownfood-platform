import json
from datetime import date
from zipfile import ZipFile

from openpyxl import Workbook

from packages.core.pricing.estimator_v1 import PriceBaseline
from services.pipelines.connectors import pricing_indices, usda_cn, usda_fdc
from services.pipelines.seed_local import FIXTURES


def test_workbook_and_zip_formats(tmp_path, monkeypatch):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(
        [
            "Food As Purchased (AP)",
            "Purchase Unit",
            "Servings per Purchase Unit, Edible Portion (EP)",
            "Serving Size per Meal Contribution",
        ]
    )
    sheet.append(["Tomatoes, Canned", "No. 10 Can (108 oz)", 24, "1/2 cup drained"])
    report = workbook.create_sheet("Active Valid Labels")
    report.append(["CN #", "Product Description", "Serving Size", "Company Name"])
    report.append(["000012", "Patties", "Each 2.00 oz Patty", "Synthetic Brand"])
    path = tmp_path / "cn.xlsx"
    workbook.save(path)
    yield_row, cn_label = usda_cn.ingest(path)
    assert yield_row.pack == "#10 CN"
    assert yield_row.servings_per_inner == 24
    assert yield_row.serving.unit == "ml"
    assert cn_label.identifiers[0].identifier_value == "000012"
    assert cn_label.serving.unit == "g"
    assert yield_row.evidence.key.endswith(".xlsx")
    bundle = tmp_path / "fdc.zip"
    with ZipFile(bundle, "w") as archive:
        archive.write(FIXTURES / "fdc_foundation.json", "download/foundation.json")
    assert next(usda_fdc.ingest(bundle)).evidence.key.endswith(".zip")


def test_pricing_refreshes_from_replay(tmp_path, monkeypatch):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    sample = PriceBaseline.model_validate(
        {
            "category": "protein",
            "source": "BLS",
            "series": "test",
            "source_url": "https://www.bls.gov",
            "as_of_date": "2025-01-01",
            "unit": "lb",
            "dollars_per_unit": 2,
            "synthetic": True,
        }
    )
    bls = tmp_path / "bls.json"
    bls.write_text(
        json.dumps(
            {
                "Results": {
                    "series": [
                        {
                            "data": [
                                {"year": "2025", "period": "M12", "value": "3"},
                                {"year": "2026", "period": "M01", "value": "4"},
                                {"year": "2026", "period": "M13", "value": "99"},
                            ]
                        }
                    ]
                }
            }
        )
    )
    ams = tmp_path / "ams.json"
    ams.write_text('{"results":[{"price":"4.5"},{"price":"5.5"}]}')
    assert pricing_indices.refresh_bls(sample, path=bls)[1].as_of_date == date(2026, 1, 1)
    _, fresh = pricing_indices.refresh_ams(
        sample, url=pricing_indices.AMS_URL, price_field="price", report_date="2026-01-01", path=ams
    )
    assert fresh.dollars_per_unit == 5 and fresh.source == "USDA_AMS" and not fresh.synthetic


def test_remote_download_streams_and_uploads_file(tmp_path, monkeypatch):
    import hashlib
    from contextlib import contextmanager

    import httpx

    from services.pipelines.connectors import bulk

    data = (FIXTURES / "fdc_branded.json").read_bytes()

    class Source(httpx.SyncByteStream):
        def __iter__(self):
            for start in range(0, len(data), 47):
                yield data[start : start + 47]

    @contextmanager
    def http_stream(url, **kwargs):
        response = httpx.Response(200, stream=Source())
        try:
            yield response
        finally:
            response.close()

    captured = []

    class BronzeClient:
        def list_objects_v2(self, **kwargs):
            return {"Contents": []}

        def upload_file(self, filename, bucket, key, ExtraArgs):
            from pathlib import Path

            with Path(filename).open("rb") as raw:
                digest = hashlib.file_digest(raw, "sha256").hexdigest()
            assert ExtraArgs["Metadata"]["sha256"] == digest
            captured.append((filename, bucket, key))

    monkeypatch.setattr(bulk, "response_stream", http_stream)
    monkeypatch.setattr(bulk.boto3, "client", lambda *a, **kw: BronzeClient())
    monkeypatch.setenv("S3_BUCKET_BRONZE", "test-bucket")
    stream = usda_fdc.ingest(url="https://fdc.nal.usda.gov/foods.json")
    assert captured == []
    row = next(stream)
    assert row.evidence.checksum == hashlib.sha256(data).hexdigest()
    assert captured[0][1:] == ("test-bucket", row.evidence.key)
    stream.close()
    from pathlib import Path

    assert not Path(captured[0][0]).exists()
