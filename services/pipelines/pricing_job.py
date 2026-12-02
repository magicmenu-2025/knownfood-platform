"""Refresh independent public series and atomically replace a complete Silver snapshot."""

import json
from datetime import date
from decimal import Decimal
from typing import Any

import httpx
from botocore.exceptions import ClientError
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from packages.core.pricing.estimator_v1 import PriceBaseline
from services.pipelines.connectors import pricing_indices, public_bids
from services.pipelines.connectors.source import SourceHTTPError
from services.pipelines.enrichment.normalize_silver import evidence_for
from services.pipelines.enrichment.reprice import reprice_all

LATEST = "indices/latest.json"


class PriceFeed(BaseModel):
    baseline: PriceBaseline
    url: str
    price_field: str | None = None
    report_date: str | None = None
    lookback_days: int = Field(default=30, ge=1, le=366)
    unit_multiplier: Decimal = Field(default=Decimal(1), gt=0)
    row_filter: dict[str, str] = Field(default_factory=dict)


def snapshot(s3: Any, bucket: str, key: str = LATEST) -> tuple[list[PriceBaseline], str | None]:
    try:
        obj = s3.get_object(Bucket=bucket, Key=key)
    except ClientError as exc:
        if exc.response["Error"]["Code"] in {"NoSuchKey", "404", "NotFound"}:
            return [], None
        if exc.response["Error"]["Code"] in {"403", "AccessDenied"}:
            # S3 may mask a missing key with 403 for a prefix-limited worker.
            matches = s3.list_objects_v2(Bucket=bucket, Prefix=key, MaxKeys=1)
            if not any(item["Key"] == key for item in matches.get("Contents", [])):
                return [], None
        raise
    with obj["Body"] as body:
        return [PriceBaseline.model_validate(r) for r in json.load(body)], obj["ETag"]


def refresh(
    db: Session,
    s3: Any,
    bucket: str,
    feeds: list[PriceFeed],
    bids: list[public_bids.BidFeed],
    as_of: date,
) -> None:
    if not feeds and not bids:
        raise ValueError("Configure at least one pricing source")
    previous, etag = snapshot(s3, bucket)

    def identity(row: PriceBaseline) -> tuple[str, ...]:
        return (row.source, row.series, row.category, row.unit, row.region, row.channel or "")

    active = {identity(row): row for row in previous}
    changed = False
    configured: list[PriceFeed | public_bids.BidFeed] = [*feeds, *bids]
    for feed in configured:
        try:
            if isinstance(feed, public_bids.BidFeed):
                incoming = public_bids.calibrate(feed)
                if not incoming:
                    raise pricing_indices.NoObservation("No comparable bid awards")
            elif feed.baseline.source == "BLS":
                incoming = [pricing_indices.refresh_bls(feed.baseline, url=feed.url)]
            elif feed.baseline.source == "USDA_AMS" and feed.price_field:
                incoming = [
                    pricing_indices.refresh_ams(
                        feed.baseline,
                        url=feed.url,
                        price_field=feed.price_field,
                        report_date=feed.report_date,
                        lookback_days=feed.lookback_days,
                        today=as_of,
                        row_filter=feed.row_filter,
                        unit_multiplier=feed.unit_multiplier,
                    )
                ]
            else:
                raise ValueError("An AMS feed requires a report section URL and price_field")
        except (SourceHTTPError, httpx.TransportError, pricing_indices.NoObservation) as exc:
            if isinstance(exc, SourceHTTPError) and exc.status < 500 and exc.status != 429:
                raise
            print(
                json.dumps(
                    {
                        "level": "WARNING",
                        "event": "pricing_feed_unavailable",
                        "series": feed.category
                        if isinstance(feed, public_bids.BidFeed)
                        else feed.baseline.series,
                        "reason": type(exc).__name__,
                    }
                ),
                flush=True,
            )
            continue
        with db.begin():
            for bronze, observation in incoming:
                excerpt = observation.model_dump(mode="json")
                if isinstance(feed, public_bids.BidFeed):
                    excerpt["public_domain_basis"] = feed.public_domain_basis
                evidence_for(db, bronze, excerpt)
                key = identity(observation)
                prior = active.get(key)
                if (
                    prior is None or prior.as_of_date <= observation.as_of_date
                ) and prior != observation:
                    active[key] = observation
                    changed = True
    if not active:
        raise ValueError("No valid pricing series available")
    baselines = list(active.values())
    if changed:
        condition = {"IfMatch": etag} if etag else {"IfNoneMatch": "*"}
        s3.put_object(
            Bucket=bucket,
            Key=LATEST,
            Body=json.dumps([r.model_dump(mode="json") for r in baselines]).encode(),
            ContentType="application/json",
            **condition,
        )
    reprice_all(db, baselines, as_of)
