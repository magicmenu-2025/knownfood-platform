import hashlib
import json
import os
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
    parts = urlsplit(url)
    fields = [
        (name, value)
        for name, value in parse_qsl(parts.query, keep_blank_values=True)
        if name.lower()
        not in {"api_key", "apikey", "access_token", "key", "token", "password", "secret"}
    ]
    public_url = urlunsplit(
        (parts.scheme, parts.netloc.rsplit("@", 1)[-1], parts.path, urlencode(fields), "")
    )
    return Bronze(key, digest, public_url, datetime.now(UTC), source, tier)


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

    def approved(target: httpx.URL) -> bool:
        domains = ("usda.gov", "bls.gov", "fda.gov")
        return (
            target.scheme == "https"
            and not target.userinfo
            and any(
                target.host == domain or target.host.endswith("." + domain) for domain in domains
            )
        )

    target = httpx.URL(url)
    with httpx.Client(timeout=90, follow_redirects=False) as client:
        for _ in range(5):
            if not approved(target):
                raise ValueError(
                    "Public-domain live sources must use official USDA, FDA or BLS HTTPS URLs"
                )
            response = client.request(method, target, params=params, json=body, auth=auth)
            destination = response.next_request
            if destination is None:
                break
            if destination.url.host != target.host:
                auth = None
            target = destination.url
            method = destination.method
            body = body if method == "POST" else None
            params = None
        else:
            raise ValueError("Too many redirects from source")
    if not response.is_success:
        raise ValueError(f"Official source returned HTTP {response.status_code} ({target.host})")
    return response.content


def load(
    source: str,
    url: str,
    path: Path | None = None,
    *,
    params: dict[str, str | int] | None = None,
    method: str = "GET",
    body: JSONDict | None = None,
    auth: tuple[str, str] | None = None,
    zipped_json: bool = False,
) -> tuple[Bronze, Any]:
    payload = fetch(url, path, params=params, method=method, body=body, auth=auth)
    extension = "json"
    if zipped_json and payload.startswith(b"PK"):
        from io import BytesIO
        from zipfile import ZipFile

        with ZipFile(BytesIO(payload)) as bundle:
            files = [entry for entry in bundle.namelist() if entry.lower().endswith(".json")]
            if len(files) != 1:
                raise ValueError("Expected exactly one FoodData Central JSON file in the archive")
            parsed = json.loads(bundle.read(files[0]))
        extension = "zip"
    else:
        parsed = json.loads(payload)
    return archive(
        payload, source, url, LicenseTier.PUBLIC_DOMAIN_US_GOV, extension=extension
    ), parsed


def rows(payload: Any, *keys: str) -> list[JSONDict]:
    if isinstance(payload, dict):
        for key in keys:
            if key in payload:
                return rows(payload[key])
        return [payload]
    if isinstance(payload, list) and all(isinstance(row, dict) for row in payload):
        return cast(list[JSONDict], payload)
    raise ValueError("Expected source JSON records")
