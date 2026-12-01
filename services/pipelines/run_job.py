"""Fargate entry point for configured public-source feeds."""

import argparse
import json
import os
from datetime import UTC, datetime
from urllib.parse import urlsplit

import boto3
from pydantic import BaseModel, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from packages.core.db import database_url
from packages.core.pricing.estimator_v1 import PriceBaseline
from services.pipelines.connectors import openfda_recalls, pricing_indices, usda_cn, usda_fdc
from services.pipelines.enrichment.normalize_silver import evidence_for
from services.pipelines.enrichment.publish_gold import publish_gold


class PriceFeed(BaseModel):
    baseline: PriceBaseline
    url: str
    price_field: str | None = None
    report_date: str | None = None


class Feeds(BaseModel):
    fdc_urls: list[str] = Field(default_factory=list)
    cn_urls: list[str] = Field(default_factory=list)
    recall_pages: int = Field(default=1, ge=1, le=1000)
    pricing: list[PriceFeed] = Field(default_factory=list)
    # Optional prior pricing output, in the same Silver bucket.
    baseline_key: str | None = None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("job", choices=["recalls", "pricing", "fdc", "cn"])
    job = parser.parse_args().job
    location = urlsplit(os.environ["FEED_CONFIG_S3_URI"])
    if location.scheme != "s3" or not location.netloc:
        raise ValueError("FEED_CONFIG_S3_URI requires an S3 object address")
    s3 = boto3.client("s3")
    bucket = location.netloc
    cfg = Feeds.model_validate_json(
        s3.get_object(Bucket=bucket, Key=location.path.lstrip("/"))["Body"].read()
    )
    supplier_secret = os.getenv("FEED_SECRET_ARN")
    if supplier_secret:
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
            if job == "recalls":
                for recall in openfda_recalls.ingest(pages=cfg.recall_pages):
                    with db.begin():
                        openfda_recalls.publish(db, recall)
            elif job == "pricing":
                if not cfg.pricing:
                    raise ValueError("Configure at least one pricing feed")
                observations = []
                for feed in cfg.pricing:
                    if feed.baseline.source == "BLS":
                        bronze, item = pricing_indices.refresh_bls(feed.baseline, url=feed.url)
                    elif feed.price_field and feed.report_date:
                        bronze, item = pricing_indices.refresh_ams(
                            feed.baseline,
                            url=feed.url,
                            price_field=feed.price_field,
                            report_date=feed.report_date,
                        )
                    else:
                        raise ValueError("An AMS feed requires price_field and report_date")
                    with db.begin():
                        evidence_for(db, bronze, item.model_dump(mode="json"))
                    observations.append(item.model_dump(mode="json"))
                s3.put_object(
                    Bucket=bucket,
                    Key="indices/latest.json",
                    Body=json.dumps(observations).encode(),
                    ContentType="application/json",
                )
            else:
                baselines = []
                if cfg.baseline_key:
                    saved = s3.get_object(Bucket=bucket, Key=cfg.baseline_key)["Body"].read()
                    baselines = [PriceBaseline.model_validate(row) for row in json.loads(saved)]
                urls = cfg.fdc_urls if job == "fdc" else cfg.cn_urls
                if not urls:
                    raise ValueError(f"Configure at least one {job} source URL")
                for url in urls:
                    records = usda_fdc.ingest(url=url) if job == "fdc" else usda_cn.ingest(url=url)
                    for row in records:
                        with db.begin():
                            publish_gold(db, row, baselines, datetime.now(UTC).date())
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
