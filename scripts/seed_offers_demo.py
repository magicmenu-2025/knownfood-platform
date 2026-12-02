"""Seed three synthetic supplier offers using the same validation and storage as the API."""

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    # Support both direct execution from a checkout and python -m scripts.seed_offers_demo.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from packages.core.db import database_url
from packages.core.schemas.supply import SupplierOfferV1
from packages.core.supply import store_offer

DEMO_DIR = Path(__file__).resolve().parent / "demo_offers"
DEMO_NAMES = ("broadline", "local-colorado", "south-denver-retail")


def seed_offers(db: Session) -> int:
    created = 0
    for name in DEMO_NAMES:
        path = DEMO_DIR / f"{name}.json"
        offer = SupplierOfferV1.model_validate(json.loads(path.read_text(encoding="utf-8")))
        result = store_offer(db, offer)
        if result == "conflict":
            raise ValueError(f"Demo offer ID already used by a different payload: {path.name}")
        created += result == "created"
    return created


def main() -> None:
    engine = create_engine(database_url())
    try:
        with Session(engine) as db, db.begin():
            created = seed_offers(db)
    finally:
        engine.dispose()
    print(f"Created {created} demo supplier offer(s)")


if __name__ == "__main__":
    main()
