import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook
from pydantic import ValidationError

from packages.core.enums import Channel, LicenseTier
from packages.core.parsers.pack_size import parse_pack_size
from packages.core.pricing.estimator_v1 import estimate_price
from services.pipelines.connectors import pricing_indices, public_bids
from services.pipelines.run_job import Feeds

CONFIG = Path(__file__).resolve().parents[2] / "infra/config/feeds.prod.example.json"


@pytest.mark.parametrize("report_date", ["latest", None])
def test_rolling_ams_keeps_latest_comparable_day(tmp_path, monkeypatch, report_date):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    feed = Feeds.model_validate_json(CONFIG.read_bytes()).pricing[0]
    path = tmp_path / "ams.json"
    path.write_text(
        json.dumps(
            {
                "results": [
                    {"report_date": day, "trim_description": grade, "weighted_average": val}
                    for day, grade, val in [
                        ("01/04/2026", "Ground Beef 73%", 200),
                        ("01/02/2026", "Ground Beef 73%", 70),
                        ("12/02/2025", "Ground Beef 73%", 35),
                        ("01/05/2026", "other", 900),
                        ("01/04/2026", "Ground Beef 73%", 250),
                        ("01/07/2026", "Ground Beef 73%", 900),
                    ]
                ]
            }
        )
    )
    args = dict(
        url=feed.url,
        price_field=feed.price_field,
        report_date=report_date,
        path=path,
        unit_multiplier=feed.unit_multiplier,
        row_filter=feed.row_filter,
    )
    bronze, observation = pricing_indices.refresh_ams(feed.baseline, today=date(2026, 1, 6), **args)
    assert observation.as_of_date == date(2026, 1, 4) and observation.dollars_per_unit == Decimal(
        "2.25"
    )
    assert bronze.license_tier == LicenseTier.PUBLIC_DOMAIN_US_GOV
    with pytest.raises(pricing_indices.NoObservation):
        pricing_indices.refresh_ams(feed.baseline, today=date(2026, 3, 1), **args)


def test_bls_index_rescales_dated_benchmark(tmp_path, monkeypatch):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    feed = Feeds.model_validate_json(CONFIG.read_bytes()).pricing[1]
    path = tmp_path / "cpi.json"
    path.write_text(
        json.dumps(
            {
                "status": "REQUEST_SUCCEEDED",
                "Results": {
                    "series": [
                        {
                            "seriesID": feed.baseline.series,
                            "data": [
                                {
                                    "year": "2026",
                                    "period": "M11",
                                    "value": str(feed.baseline.anchor_index * Decimal("1.10")),
                                }
                            ],
                        }
                    ]
                },
            }
        )
    )
    _, observation = pricing_indices.refresh_bls(feed.baseline, path=path)
    assert observation.index_ratio == Decimal("1.10")
    assert observation.dollars_per_unit == feed.baseline.dollars_per_unit
    with pytest.raises(ValueError, match="benchmark"):
        pricing_indices.refresh_bls(
            feed.baseline.model_copy(update={"anchor_index": None}), path=path
        )


@pytest.mark.parametrize("ext", ["xlsx", "csv"])
def test_public_bid_calibration_scopes_channel_region_and_units(tmp_path, monkeypatch, ext):
    monkeypatch.setenv("BRONZE_DIR", str(tmp_path / "bronze"))
    feed = public_bids.BidFeed(
        url="https://example.gov/published/awards." + ext,
        category="beans",
        public_domain_basis="Explicit public-domain dedication for fixture awards",
        license_tier="PUBLIC_DOMAIN_US_GOV",
    )
    with pytest.raises(ValidationError):
        public_bids.BidFeed.model_validate(
            {**feed.model_dump(), "license_tier": "ODBL_SHARE_ALIKE_ISOLATED"}
        )
    header = [
        "brand",
        "mfr_num",
        "gtin",
        "description",
        "pack_size",
        "unit_price",
        "pricing_uom",
        "region",
        "bid_date",
    ]
    data = [
        header,
        ["Brand", "001", "000123456789", "Beans", "4/5 LB", 40, "CS", "US-CO", "2025-10-10"],
        ["Brand", "002", "", "Beans", "4/5 LB", 10, "EA", "US-CO", "2025-10-10"],
        ["Brand", "003", "", "Beans", "40 LB", 90, "LB", "US-CO", "2025-10-01"],
    ]
    path = tmp_path / ("awards." + ext)
    if ext == "csv":
        import csv

        with path.open("w", newline="") as stream:
            csv.writer(stream).writerows(data)
    else:
        workbook = Workbook()
        for row in data:
            workbook.active.append(row)
        workbook.save(path)
    _, line = next(public_bids.ingest(feed, path))
    assert line.mfr_num == "001" and line.gtin == "000123456789"
    [(bronze, baseline)] = public_bids.calibrate(feed, path)
    assert bronze.license_tier == LicenseTier.PUBLIC_DOMAIN_US_GOV
    assert baseline.dollars_per_unit == 2 and baseline.region == "US-CO"
    args = ("beans", parse_pack_size("4/5 LB"))
    band = estimate_price(
        *args, Channel.FOODSERVICE_BROADLINE, [baseline], date(2026, 1, 1), "US-CO"
    )
    assert band.price_mid == 40
    assert estimate_price(*args, Channel.RETAIL, [baseline], date(2026, 1, 1), "US-CO") is None
    assert (
        estimate_price(*args, Channel.FOODSERVICE_BROADLINE, [baseline], date(2026, 1, 1)) is None
    )
