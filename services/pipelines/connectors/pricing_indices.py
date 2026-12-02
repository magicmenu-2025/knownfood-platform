import os
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit

import httpx

from packages.core.pricing.estimator_v1 import PriceBaseline

from .source import Bronze, load, public_url, rows

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
AMS_URL = "https://marsapi.ams.usda.gov/services/v1.2/reports"


def ingest(path: Path | None = None, *, url: str = BLS_URL) -> tuple[Bronze, list[PriceBaseline]]:
    bronze, payload = load("pricing_indices", url, path)
    return bronze, [PriceBaseline.model_validate(row) for row in rows(payload, "baselines")]


class NoObservation(ValueError):
    """No usable government observation was published for this series/window."""


def refresh_bls(
    baseline: PriceBaseline, *, url: str = BLS_URL, path: Path | None = None
) -> tuple[Bronze, PriceBaseline]:
    bronze, payload = load("pricing_bls", url.rstrip("/") + "/" + baseline.series, path)
    if payload.get("status", "REQUEST_SUCCEEDED") != "REQUEST_SUCCEEDED":
        raise NoObservation("BLS did not publish a successful series response")
    observations = [
        entry
        for series in payload["Results"]["series"]
        if series.get("seriesID", baseline.series) == baseline.series
        for entry in series["data"]
        if entry["period"] in {f"M{i:02}" for i in range(1, 13)}
        and entry.get("value") not in (None, "", "-")
    ]
    if not observations:
        raise NoObservation("BLS series has no monthly observations")
    latest = max(observations, key=lambda entry: (entry["year"], entry["period"]))
    day = date(int(latest["year"]), int(latest["period"][1:]), 1)
    value = Decimal(latest["value"])
    if baseline.series.startswith(("CU", "CW", "SU", "WP", "PC")):
        if not (baseline.anchor_index and baseline.anchor_source_url and baseline.anchor_date):
            raise ValueError("CPI/PPI requires a dated dollar benchmark and its reference index")
        if day < baseline.anchor_date:
            raise NoObservation("BLS observation predates its anchor")
        dollars, ratio = baseline.dollars_per_unit, value / baseline.anchor_index
    elif baseline.series.startswith("AP") or path is not None:
        dollars, ratio = value, Decimal(1)
    else:
        raise ValueError("BLS pricing requires an average-price series or an anchored CPI/PPI")
    return bronze, PriceBaseline.model_validate(
        {
            **baseline.model_dump(),
            "dollars_per_unit": dollars,
            "index_ratio": ratio,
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
    report_date: str | None = None,
    path: Path | None = None,
    lookback_days: int = 30,
    today: date | None = None,
    unit_multiplier: Decimal = Decimal(1),
    row_filter: dict[str, str] | None = None,
) -> tuple[Bronze, PriceBaseline]:
    key = os.getenv("AMS_API_KEY") if urlsplit(url).hostname == "marsapi.ams.usda.gov" else None
    rolling = report_date in (None, "latest")
    end = (today or date.today()) if rolling else date.fromisoformat(str(report_date))
    start = end - timedelta(days=lookback_days - 1) if rolling else end
    query = end.strftime("%m/%d/%Y")
    if rolling:
        query = start.strftime("%m/%d/%Y") + ":" + query
    section = httpx.URL(url)
    conditions = [
        term
        for term in section.params.get("q", "").split(";")
        if term and term.partition("=")[0].strip().lower() != "report_date"
    ]

    def report_url(window: str) -> str:
        return str(
            section.copy_merge_params({"q": ";".join([*conditions, "report_date=" + window])})
        )

    bronze, payload = load(
        "pricing_ams",
        report_url(query),
        path,
        auth=(key, "") if key and path is None else None,
    )
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise NoObservation("AMS section has no report rows")
    prices: dict[date, list[Decimal]] = defaultdict(list)
    for row in payload["results"]:
        if any(row.get(k) != v for k, v in (row_filter or {}).items()):
            continue
        stamp = row.get("report_date")
        if not stamp and rolling:
            continue
        day = (
            datetime.strptime(stamp, "%m/%d/%Y").date()
            if stamp and "/" in stamp
            else date.fromisoformat(stamp)
            if stamp
            else end
        )
        price = row.get(price_field)
        if start <= day <= end and price not in (None, "", "-", "N/A"):
            value = Decimal(str(price).replace(",", "")) * unit_multiplier
            if value.is_finite() and value > 0:
                prices[day].append(value)
    if not prices:
        raise NoObservation("No comparable AMS observations in report window")
    newest = max(prices)
    return bronze, PriceBaseline.model_validate(
        {
            **baseline.model_dump(),
            "source_url": public_url(report_url(newest.strftime("%m/%d/%Y"))),
            "source": "USDA_AMS",
            "as_of_date": newest,
            "dollars_per_unit": median(prices[newest]),
            "index_ratio": 1,
            "synthetic": False,
        }
    )
