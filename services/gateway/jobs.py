"""Short-lived private model jobs for work that exceeds API Gateway's deadline."""

import asyncio
import hashlib
import json
import os
import secrets
import time
import zlib
from uuid import UUID, uuid4

import boto3
from botocore.exceptions import ClientError
from fastapi import HTTPException

from services.gateway.authoring import (
    AuditRequest,
    SynthesisRequest,
    audit,
    check_protocols,
    context,
    synthesize,
)
from services.gateway.upstream import dag_record


def table():
    return boto3.client("dynamodb", region_name="us-east-1"), os.environ["PHYSICS_DEMO_TABLE"]


def lookup_key(job_id: UUID, token: str):
    digest = hashlib.sha256(token.encode()).hexdigest()
    return {"id": {"S": f"job/{job_id}/{digest}"}}


async def submit(req: AuditRequest | SynthesisRequest, headers: dict[str, str]) -> dict:
    await check_protocols(req, headers)
    ctx = await context(req, headers)
    body = req.model_dump(mode="json", exclude_none=True)
    for key in ("twin_id", "station_id"):
        body.pop(key, None)
    body["kitchen_context"] = ctx.model_dump()
    if isinstance(req, AuditRequest) and req.dag_id:
        record, _ = await dag_record(req.dag_id, headers)
        body.pop("dag_id")
        body["dag"] = record["revision"]["graph"] | {"dag_id": record["canonical_uri"]}
    identifier, token = uuid4(), secrets.token_urlsafe(32)
    key = lookup_key(identifier, token)
    event = json.dumps(
        {
            "key": key,
            "kind": "audit" if isinstance(req, AuditRequest) else "synthesize",
            "body": body,
        }
    ).encode()
    if len(event) > 900000:
        raise HTTPException(413, "Model job exceeds maximum size")
    client, name = table()
    now = int(time.time())
    client.put_item(
        TableName=name,
        Item=key
        | {
            "expires_at": {"N": str(now + 3600)},
            "started": {"N": str(now)},
            "status": {"S": "QUEUED"},
        },
    )
    boto3.client("lambda", region_name="us-east-1").invoke(
        FunctionName=os.environ["PHYSICS_WORKER"], InvocationType="Event", Payload=event
    )
    return {
        "status": "QUEUED",
        "job_id": str(identifier),
        "job_token": token,
        "poll_path": f"/v1/physics/jobs/{identifier}",
        "poll_header": "X-Job-Token",
    }


def fetch(identifier: UUID, token: str | None):
    if not token or len(token) > 100:
        raise HTTPException(404, "Job unavailable")
    client, name = table()
    item = client.get_item(
        TableName=name, Key=lookup_key(identifier, token), ConsistentRead=True
    ).get("Item")
    now = time.time()
    if not item or now >= int(item["expires_at"]["N"]):
        raise HTTPException(404, "Job unavailable")
    if "result" in item:
        return json.loads(zlib.decompress(item["result"]["B"]))
    if now - int(item["started"]["N"]) > 240:
        raise HTTPException(503, "Model job exceeded its execution deadline")
    return {"status": item["status"]["S"], "job_id": str(identifier)}


def worker(event, _context):
    client, name = table()
    key = event["key"]
    try:
        client.update_item(
            TableName=name,
            Key=key,
            UpdateExpression="SET #s=:run",
            ConditionExpression="#s=:queued",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":run": {"S": "RUNNING"}, ":queued": {"S": "QUEUED"}},
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return
        raise
    try:
        result = (
            asyncio.run(audit(AuditRequest.model_validate(event["body"]), {}, prepared=True))
            if event["kind"] == "audit"
            else asyncio.run(
                synthesize(SynthesisRequest.model_validate(event["body"]), {}, prepared=True)
            )
        )
    except HTTPException as exc:
        result = {"status": "FAILED", "detail": str(exc.detail)}
    except (ValueError, KeyError):
        result = {"status": "FAILED", "detail": "The proposed graph could not be validated."}
    packed = zlib.compress(json.dumps(result, separators=(",", ":")).encode())
    if len(packed) > 370000:
        packed = zlib.compress(
            b'{"status":"FAILED","detail":"Model result exceeded the response size limit."}'
        )
    client.update_item(
        TableName=name,
        Key=key,
        UpdateExpression="SET #s=:done,#r=:result",
        ExpressionAttributeNames={"#s": "status", "#r": "result"},
        ExpressionAttributeValues={":done": {"S": "FINISHED"}, ":result": {"B": packed}},
    )
