import os
from pathlib import Path
from urllib.parse import urlsplit

from packages.core.pricing.estimator_v1 import PriceBaseline

from .source import Bronze, load, rows

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
AMS_URL = "https://marsapi.ams.usda.gov/services/v1.2/reports"


def ingest(path: Path | None = None, *, url: str = BLS_URL) -> tuple[Bronze, list[PriceBaseline]]:
    bronze, payload = load("pricing_indices", url, path)
    return bronze, [PriceBaseline.model_validate(row) for row in rows(payload, "baselines")]


def refresh_bls(
    baseline: PriceBaseline, *, url: str = BLS_URL, path: Path | None = None
) -> tuple[Bronze, PriceBaseline]:
    from datetime import date
    from decimal import Decimal

    bronze, payload = load("pricing_bls", url.rstrip("/") + "/" + baseline.series, path)
    observations = [
        entry
        for series in payload["Results"]["series"]
        for entry in series["data"]
        if entry["period"] in {f"M{i:02}" for i in range(1, 13)}
    ]
    latest = max(observations, key=lambda entry: (entry["year"], entry["period"]))
    day = date(int(latest["year"]), int(latest["period"][1:]), 1)
    # The caller selects a BLS dollar-denominated average-price series with matching units.
    return bronze, PriceBaseline.model_validate(
        {
            **baseline.model_dump(),
            "dollars_per_unit": Decimal(latest["value"]),
            "source_url": bronze.source_url,
            "source": "BLS",
            "as_of_date": day,
            "synthetic": False,
        }
    )


def refresh_ams(
    baseline: PriceBaseline,
    *,
    url: str,
    price_field: str,
    report_date: str,
    path: Path | None = None,
) -> tuple[Bronze, PriceBaseline]:
    """Load a caller-selected AMS report with preselected comparable unit and price column."""
    from decimal import Decimal
    from statistics import median

    key = (
        os.getenv("AMS_API_KEY")
        if path is None and urlsplit(url).hostname == "marsapi.ams.usda.gov"
        else None
    )
    bronze, payload = load("pricing_ams", url, path, auth=(key, "") if key else None)
    report_rows = rows(payload, "results")
    prices = [
        Decimal(str(row[price_field])) for row in report_rows if row.get(price_field) is not None
    ]
    return bronze, PriceBaseline.model_validate(
        {
            **baseline.model_dump(),
            "source_url": url,
            "source": "USDA_AMS",
            "as_of_date": report_date,
            "dollars_per_unit": median(prices),
            "synthetic": False,
        }
    )
