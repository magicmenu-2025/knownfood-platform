"""Resolve only SHA-256-addressed station photos from the configured KnownFood bucket."""

import base64
import hashlib
import os
import re

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException


def station_photo(uri: str, owner: str) -> str:
    bucket = os.environ.get("PLATING_PHOTO_BUCKET")
    if not bucket:
        raise HTTPException(
            422, "Upload calibrated image bytes or configure a station photo bucket"
        )
    match = re.fullmatch(
        r"s3://"
        + re.escape(bucket)
        + "/(plating/"
        + re.escape(owner)
        + r"/([a-f0-9]{64})\.(?:jpg|png))",
        uri,
    )
    if not match:
        raise HTTPException(422, "Expected an owner-scoped, checksum-addressed station photo")
    try:
        response = boto3.client("s3").get_object(Bucket=bucket, Key=match[1])
        with response["Body"] as stream:
            raw = stream.read(1_000_001)
    except (BotoCoreError, ClientError) as exc:
        raise HTTPException(422, "Station photo unavailable") from exc
    if len(raw) > 1_000_000 or hashlib.sha256(raw).hexdigest() != match[2]:
        raise HTTPException(422, "Station photo failed size or checksum verification")
    return base64.b64encode(raw).decode("ascii")
