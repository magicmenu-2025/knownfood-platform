import json
import os
import resource
import sys
from collections.abc import Iterator
from datetime import date
from itertools import chain, islice
from time import monotonic

from sqlalchemy import text
from sqlalchemy.orm import Session

from packages.core.enums import LicenseTier
from packages.core.models.catalog import IngestCheckpoint
from packages.core.pricing.estimator_v1 import PriceBaseline

from .normalize_silver import RawProduct
from .publish_gold import BatchResolution, publish_gold


def ingest_batches(
    db: Session,
    records: Iterator[RawProduct],
    baselines: list[PriceBaseline],
    as_of: date,
    batch_size: int | None = None,
    *,
    selection_hash: str | None = None,
) -> int:
    size = int(os.getenv("INGEST_BATCH_SIZE", "1000")) if batch_size is None else batch_size
    if not 1 <= size <= 2500:
        raise ValueError("INGEST_BATCH_SIZE must be between 1 and 2500")
    first = next(records, None)
    if first is None:
        return 0
    source = first.evidence
    stream = chain([first], records)
    # A filtered stream has different row offsets from the full source release.
    checkpoint_url = (
        (source.source_url + "#selection=" + selection_hash)
        if selection_hash
        else source.source_url
    )
    key = (checkpoint_url, source.checksum)
    processed = 0
    start = monotonic()
    if source.license_tier == LicenseTier.ODBL_SHARE_ALIKE_ISOLATED:
        raise ValueError("ODbL records cannot enter the canonical pipeline")
    while rows := list(islice(stream, size)):
        if any(r.evidence != source for r in rows):
            raise ValueError("A batch stream must belong to one archived source")
        with db.begin():
            db.execute(text("SELECT pg_advisory_xact_lock(846301)"))
            checkpoint = db.get(IngestCheckpoint, key, populate_existing=True)
            committed = checkpoint.processed if checkpoint else 0
            # Keep completed offsets too: replaying a release containing two versions of
            # the same GTIN must not reinstate the earlier formulation.
            pending = rows[max(0, committed - processed) :]
            changed = inserted = anomalies = 0
            processed += len(rows)
            if pending:
                batch = BatchResolution.load(db, pending, as_of if baselines else None)
                changed = sum(publish_gold(db, row, baselines, as_of, batch)[1] for row in pending)
                inserted, anomalies = batch.inserted, batch.anomalies
                if checkpoint is None:
                    db.add(
                        IngestCheckpoint(source_url=key[0], checksum=key[1], processed=processed)
                    )
                else:
                    checkpoint.processed = processed
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(
            json.dumps(
                dict(
                    event="ingest_batch",
                    source=source.source_system,
                    checksum=source.checksum,
                    processed=processed,
                    batch_count=len(rows),
                    inserted=inserted,
                    new_formulation_versions=changed,
                    unchanged_skipped=len(rows) - changed,
                    anomalies_flagged=anomalies,
                    checkpoint_skipped=len(rows) - len(pending),
                    elapsed_sec=round(monotonic() - start, 3),
                    peak_rss_mb=round(rss / (1024**2 if sys.platform == "darwin" else 1024), 2),
                )
            ),
            flush=True,
        )
    return processed
