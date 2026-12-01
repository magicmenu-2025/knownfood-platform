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
    assert usda_fdc.ingest(bundle)[0].evidence.key.endswith(".zip")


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
