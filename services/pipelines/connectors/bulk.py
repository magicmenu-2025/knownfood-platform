"""Disk-backed raw archival. The generator owns its temporary files and open streams."""

import csv
import hashlib
import os
import shutil
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from typing import IO
from urllib.parse import urlsplit

import boto3
import ijson

from packages.core.enums import LicenseTier
from packages.core.models.base import JSONDict

from .source import Bronze, public_url, response_stream

CHUNK = 1024 * 1024


@contextmanager
def archived_file(
    source: str,
    url: str,
    path: Path | None,
    *,
    params: dict[str, str | int] | None = None,
    method: str = "GET",
    body: JSONDict | None = None,
    public_bid: bool = False,
) -> Iterator[tuple[Bronze, Path]]:
    digest = hashlib.sha256()
    with TemporaryDirectory() as directory:
        spool = Path(directory) / "payload"
        with spool.open("wb") as out:

            def copy(chunks: Iterable[bytes]) -> None:
                for chunk in chunks:
                    digest.update(chunk)
                    out.write(chunk)

            if path is None:
                with response_stream(
                    url, params=params, method=method, body=body, public_bid=public_bid
                ) as response:
                    copy(response.iter_bytes(CHUNK))
            else:
                with path.open("rb") as local:
                    copy(iter(lambda: local.read(CHUNK), b""))
        extension = (path or Path(urlsplit(url).path)).suffix.lower().lstrip(".")
        with spool.open("rb") as header:
            zipped = header.read(4) == b"PK\x03\x04"
        if zipped:
            extension = "zip" if source == "usda_fdc" else "xlsx"
        elif source == "public_bids":
            extension = "csv"
        elif extension != "csv":
            extension = "json"
        checksum = digest.hexdigest()
        key = f"{source}/{checksum}.{extension}"
        bucket = os.getenv("S3_BUCKET_BRONZE")
        if bucket:
            s3 = boto3.client(
                "s3",
                region_name=os.getenv("AWS_REGION", "us-east-1"),
                endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
            )
            matches = s3.list_objects_v2(Bucket=bucket, Prefix=key, MaxKeys=1)
            if not any(obj["Key"] == key for obj in matches.get("Contents", [])):
                s3.upload_file(
                    str(spool), bucket, key, ExtraArgs={"Metadata": {"sha256": checksum}}
                )

        else:
            dest = Path(os.getenv("BRONZE_DIR", ".bronze")) / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                with NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
                    try:
                        with spool.open("rb") as src:
                            shutil.copyfileobj(src, tmp, CHUNK)
                        tmp.close()
                        Path(tmp.name).replace(dest)
                    finally:
                        Path(tmp.name).unlink(missing_ok=True)
        yield (
            Bronze(
                key,
                checksum,
                public_url(url),
                datetime.now(UTC),
                source,
                LicenseTier.PUBLIC_DOMAIN_US_GOV,
            ),
            spool,
        )


def json_items(stream: IO[bytes], roots: set[str], single_key: str) -> Iterator[JSONDict]:
    events = ijson.parse(stream, use_float=True)
    first = next(events, None)
    if first == ("", "start_array", None):
        prefix = "item"
    else:
        for key, event, value in events:
            if key in roots and event == "start_array":
                prefix = key + ".item"
                break
            if key == "" and event == "map_key" and value == single_key:
                prefix = ""
                break
        else:
            raise ValueError("Unrecognized USDA JSON record collection")
    stream.seek(0)
    yield from ijson.items(stream, prefix, use_float=True)


def csv_rows(path: Path) -> Iterator[JSONDict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)
