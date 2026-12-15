from datetime import date
from itertools import chain
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from packages.core.db import database_url
from services.pipelines.connectors import openfda_recalls, pricing_indices, usda_cn, usda_fdc
from services.pipelines.enrichment.normalize_silver import evidence_for
from services.pipelines.enrichment.publish_gold import publish_gold
from services.pipelines.seed_diets import seed_diets

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
FIXTURE_DATE = date(2026, 1, 1)


def seed(db: Session, fixtures: Path = FIXTURES) -> tuple[int, int]:
    bronze, baselines = pricing_indices.ingest(fixtures / "pricing.json")
    for baseline in baselines:
        evidence_for(db, bronze, baseline.model_dump(mode="json"))
    products = chain(
        usda_fdc.ingest(fixtures / "fdc_branded.json"),
        usda_fdc.ingest(fixtures / "fdc_foundation.json"),
        usda_cn.ingest(fixtures / "usda_cn.json"),
    )
    total = changes = 0
    for row in products:
        total += 1
        changes += publish_gold(db, row, baselines, FIXTURE_DATE)[1]
    for recall in openfda_recalls.ingest(fixtures / "recalls.json"):
        openfda_recalls.publish(db, recall)
    return total, changes


def main() -> None:
    engine = create_engine(database_url())
    try:
        with Session(engine) as db, db.begin():
            total, changed = seed(db)
            seed_diets(db)
        print(f"Processed {total} fixture products. Published {changed} formulation versions.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
