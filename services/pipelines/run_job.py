"""Fargate entry point for configured public-source feeds."""

import argparse
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from urllib.parse import urlsplit

import boto3
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from packages.core.db import database_url
from services.pipelines.backfill_diet_facets import backfill
from services.pipelines.connectors import openfda_recalls, usda_cn, usda_fdc
from services.pipelines.connectors.public_bids import BidFeed
from services.pipelines.enrichment.batches import ingest_batches
from services.pipelines.enrichment.reprice import reprice_all
from services.pipelines.pricing_job import LATEST, PriceFeed, refresh, snapshot


class Feeds(BaseModel):
    fdc_urls: list[str] = Field(default_factory=list)
    cn_urls: list[str] = Field(default_factory=list)
    recall_url: str = openfda_recalls.URL
    public_bids: list[BidFeed] = Field(default_factory=list)
    recall_pages: int = Field(default=1, ge=1, le=1000)
    pricing: list[PriceFeed] = Field(default_factory=list)
    # Optional prior pricing output, in the same Silver bucket.
    baseline_key: str | None = None


@contextmanager
def pricing_writer(engine: Engine) -> Iterator[None]:
    """Serialize Silver publication and repricing across Fargate tasks and batch commits."""
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        connection.execute(text("SELECT pg_advisory_lock(846302)"))
        try:
            yield
        finally:
            connection.execute(text("SELECT pg_advisory_unlock(846302)"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "job", choices=["recalls", "pricing", "fdc", "cn", "reprice_all", "physics_foundation", "backfill_diet_facets"]
    )
    job = parser.parse_args().job
    if job == "backfill_diet_facets":
        engine = create_engine(database_url(), pool_pre_ping=True)
        try:
            with Session(engine) as db:
                processed = backfill(db)
            print(json.dumps({"job": job, "processed": processed}))
        finally:
            engine.dispose()
        return
    location = urlsplit(os.environ["FEED_CONFIG_S3_URI"])
    if location.scheme != "s3" or not location.netloc:
        raise ValueError("FEED_CONFIG_S3_URI requires an S3 object address")
    s3 = boto3.client("s3")
    bucket = location.netloc
    cfg = Feeds.model_validate_json(
        s3.get_object(Bucket=bucket, Key=location.path.lstrip("/"))["Body"].read()
    )
    supplier_secret = os.getenv("FEED_SECRET_ARN")
    if supplier_secret and job != "physics_foundation":
        credentials = json.loads(
            boto3.client("secretsmanager").get_secret_value(SecretId=supplier_secret)[
                "SecretString"
            ]
        )
        for key in ("FDC_API_KEY", "AMS_API_KEY"):
            if key in credentials:
                os.environ[key] = credentials[key]
    engine = create_engine(database_url(), pool_pre_ping=True)
    try:
        with Session(engine) as db:
            as_of = datetime.now(UTC).date()
            if job == "physics_foundation":
                baselines = snapshot(s3, bucket, cfg.baseline_key or LATEST)[0]
                for selection, archive in usda_fdc.physics_archives():
                    ingest_batches(db, archive, baselines, as_of, selection_hash=selection)
            elif job == "recalls":
                for recall in openfda_recalls.ingest(url=cfg.recall_url, pages=cfg.recall_pages):
                    with db.begin():
                        openfda_recalls.publish(db, recall)
            elif job in {"pricing", "reprice_all"}:
                with pricing_writer(engine):
                    if job == "pricing":
                        refresh(db, s3, bucket, cfg.pricing, cfg.public_bids, as_of)
                    else:
                        reprice_all(db, snapshot(s3, bucket)[0], as_of)
            else:
                baselines = snapshot(s3, bucket, cfg.baseline_key or LATEST)[0]
                urls = cfg.fdc_urls if job == "fdc" else cfg.cn_urls
                if not urls:
                    raise ValueError(f"Configure at least one {job} source URL")
                for url in urls:
                    records = usda_fdc.ingest(url=url) if job == "fdc" else usda_cn.ingest(url=url)
                    ingest_batches(db, records, baselines, as_of)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
