import hashlib
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from packages.core.enums import LicenseTier
from packages.core.models.base import JSONDict


@dataclass(frozen=True)
class Bronze:
    key: str
    checksum: str
    source_url: str
    retrieved_at: datetime
    source_system: str
    license_tier: LicenseTier


def archive(
    payload: bytes, source: str, url: str, tier: LicenseTier, *, extension: str = "json"
) -> Bronze:
    if tier == LicenseTier.ODBL_SHARE_ALIKE_ISOLATED:
        raise ValueError("ODbL source requires an isolated ingestion path")
    digest = hashlib.sha256(payload).hexdigest()
    key = f"{source}/{digest}.{extension}"
    bucket = os.getenv("S3_BUCKET_BRONZE")
    if bucket:
        import boto3

        boto3.client(
            "s3",
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
        ).put_object(
            Bucket=bucket,
            Key=key,
            Body=payload,
            ContentType="application/json" if extension == "json" else "application/octet-stream",
            Metadata={"sha256": digest},
        )
    else:
        destination = Path(os.getenv("BRONZE_DIR", ".bronze")) / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            from tempfile import NamedTemporaryFile

            with NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
                stream.write(payload)
            Path(stream.name).replace(destination)
    return Bronze(key, digest, public_url(url), datetime.now(UTC), source, tier)


def public_url(url: str) -> str:
    parts = urlsplit(url)
    fields = [
        (name, value)
        for name, value in parse_qsl(parts.query, keep_blank_values=True)
        if name.lower()
        not in {"api_key", "apikey", "access_token", "key", "token", "password", "secret"}
    ]
    return urlunsplit(
        (parts.scheme, parts.netloc.rsplit("@", 1)[-1], parts.path, urlencode(fields), "")
    )


def fetch(
    url: str,
    path: Path | None = None,
    *,
    params: dict[str, str | int] | None = None,
    method: str = "GET",
    body: JSONDict | None = None,
    auth: tuple[str, str] | None = None,
) -> bytes:
    if path is not None:
        return path.read_bytes()

    with response_stream(url, params=params, method=method, body=body, auth=auth) as response:
        return response.read()


@contextmanager
def response_stream(
    url: str,
    *,
    params: dict[str, str | int] | None = None,
    method: str = "GET",
    body: JSONDict | None = None,
    auth: tuple[str, str] | None = None,
    public_bid: bool = False,
) -> Iterator[httpx.Response]:
    def approved(target: httpx.URL, previous: httpx.URL | None) -> bool:
        domains = ("usda.gov", "bls.gov", "fda.gov")
        return (
            target.scheme == "https"
            and not target.userinfo
            and (
                public_bid
                and target.host.endswith(".gov")
                or (
                    previous is not None
                    and previous.host in {"www.fna.usda.gov", "www.fns.usda.gov"}
                    and target.host == "fna-bwbufwdzbabpezgc.z01.azurefd.us"
                    and target.path.startswith("/sites/default/files/")
                )
                or any(
                    target.host == domain or target.host.endswith("." + domain)
                    for domain in domains
                )
            )
        )

    previous: httpx.URL | None = None
    target = httpx.URL(url)
    with httpx.Client(timeout=90, follow_redirects=False) as client:
        for _ in range(5):
            if not approved(target, previous):
                raise ValueError(
                    "Public-domain live sources must use official USDA, FDA or BLS HTTPS URLs"
                )
            with client.stream(method, target, params=params, json=body, auth=auth) as response:
                destination = response.next_request
                if destination is None:
                    if not response.is_success:
                        raise SourceHTTPError(response.status_code, target.host)
                    yield response
                    return
                if destination.url.host != target.host:
                    auth = None
                previous, target = target, destination.url
                method = destination.method
                body = body if method == "POST" else None
                params = None
        raise ValueError("Too many redirects from source")


class SourceHTTPError(ValueError):
    def __init__(self, status: int, host: str):
        self.status = status
        super().__init__(f"Official source returned HTTP {status} ({host})")


def load(
    source: str,
    url: str,
    path: Path | None = None,
    *,
    params: dict[str, str | int] | None = None,
    method: str = "GET",
    body: JSONDict | None = None,
    auth: tuple[str, str] | None = None,
) -> tuple[Bronze, Any]:
    payload = fetch(url, path, params=params, method=method, body=body, auth=auth)
    bronze = archive(payload, source, url, LicenseTier.PUBLIC_DOMAIN_US_GOV)
    return bronze, json.loads(payload)


def rows(payload: Any, *keys: str) -> list[JSONDict]:
    if isinstance(payload, dict):
        for key in keys:
            if key in payload:
                return rows(payload[key])
        return [payload]
    if isinstance(payload, list) and all(isinstance(row, dict) for row in payload):
        return cast(list[JSONDict], payload)
    raise ValueError("Expected source JSON records")
