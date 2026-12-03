"""Lambda entrypoints for the kitchen WebSocket, telemetry batch, and schema migration."""

import asyncio
import json
import logging
import os
import time
from datetime import datetime
from functools import lru_cache
from typing import Any
from uuid import UUID

from alembic.config import Config
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine
from starlette.requests import Request

from alembic import command
from app.aws_secrets import aws_client, database_url, lambda_settings, read_secret
from app.db.models import RunGraph
from app.db.session import make_session_factory
from app.services.haccp_evaluator import ingest
from app.services.telemetry_access import admit_stream
from services.edge_bridge.adapters import Reading, normalize

logger = logging.getLogger(__name__)
Json = dict[str, Any]
settings = lru_cache(maxsize=1)(lambda_settings)


def broadcast(reading: Reading) -> None:
    """The GSI is paginated. Ignore expired rows even before DynamoDB removes them."""
    table = os.environ["CONNECTIONS_TABLE"]
    db = aws_client("dynamodb")
    gateway = aws_client("apigatewaymanagementapi", os.environ["WS_CALLBACK_URL"])
    query: Json = {
        "TableName": table,
        "IndexName": "twin_id-index",
        "KeyConditionExpression": "twin_id = :twin",
        "ExpressionAttributeValues": {":twin": {"S": str(reading.twin_id)}},
    }
    data = reading.model_dump_json().encode()
    while True:
        page = db.query(**query)
        for item in page["Items"]:
            connection = item["connection_id"]["S"]
            if int(item["expires_at"]["N"]) <= time.time():
                continue
            try:
                gateway.post_to_connection(ConnectionId=connection, Data=data)
            except gateway.exceptions.GoneException:
                db.delete_item(TableName=table, Key={"connection_id": {"S": connection}})
        if not (cursor := page.get("LastEvaluatedKey")):
            return
        query["ExclusiveStartKey"] = cursor


async def allowed(headers: dict[str, str], twin: UUID) -> bool:
    sessions = make_session_factory(settings())
    try:
        async with sessions.begin() as db:
            request = Request(
                {"type": "http", "headers": [(b"x-api-key", headers.get("x-api-key", "").encode())]}
            )
            return await admit_stream(db, request, twin)
    finally:
        await sessions.kw["bind"].dispose()


def websocket_handler(event: Json, context: Any) -> Json:
    rc = event["requestContext"]
    db = aws_client("dynamodb")
    table = os.environ["CONNECTIONS_TABLE"]
    key = {"connection_id": {"S": rc["connectionId"]}}
    if rc["routeKey"] == "$disconnect":
        db.delete_item(TableName=table, Key=key)
    elif rc["routeKey"] == "$connect":
        try:
            twin = UUID((event.get("queryStringParameters") or {}).get("twin_id", ""))
        except ValueError:
            return {"statusCode": 400}
        headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
        if not asyncio.run(allowed(headers, twin)):
            return {"statusCode": 403}
        db.put_item(
            TableName=table,
            Item={
                **key,
                "twin_id": {"S": str(twin)},
                "expires_at": {"N": str(int(time.time()) + 7200)},
            },
        )
    else:
        return {"statusCode": 400}
    return {"statusCode": 200}


async def process_records(records: list[Json], context: Any) -> Json:
    failures = []
    samples: list[tuple[datetime, str, Reading]] = []
    for record in records:
        try:
            body = json.loads(record["body"])
            twin = UUID(body["twin_id"])
            sample = (
                Reading.model_validate({k: v for k, v in body.items() if k != "broker_ts"})
                if "event" in body
                else normalize(twin, body)
            )
            samples.append((sample.event.observed_at, record["messageId"], sample))
        except (ValueError, TypeError, KeyError):
            failures.append({"itemIdentifier": record["messageId"]})
    sessions = make_session_factory(settings())
    try:
        for _, message_id, sample in sorted(samples, key=lambda row: row[:2]):
            if context.get_remaining_time_in_millis() < 5000:
                failures.append({"itemIdentifier": message_id})
                continue
            try:
                run_id = UUID(sample.event.run_graph_id.removeprefix("lk:run:"))
                async with sessions.begin() as db:
                    run = await db.scalar(
                        select(RunGraph)
                        .where(RunGraph.id == run_id, RunGraph.twin_id == sample.twin_id)
                        .with_for_update()
                    )
                    if run is None:
                        raise ValueError("Run does not belong to publishing twin")
                    await ingest(db, run, sample)
                # Replays retry delivery after the idempotent database transaction commits.
                await asyncio.to_thread(broadcast, sample)
            except Exception as exc:
                logger.warning("Telemetry record %s failed (%s)", message_id, type(exc).__name__)
                failures.append({"itemIdentifier": message_id})
    finally:
        await sessions.kw["bind"].dispose()
    return {"batchItemFailures": failures}


def ingest_handler(event: Json, context: Any) -> Json:
    return asyncio.run(process_records(event["Records"], context))


async def migrate_database(master: Json, app: Json, host: str) -> None:
    engine = create_async_engine(database_url({**master, "dbname": app["dbname"]}, host))
    try:
        async with engine.connect() as db:
            # Hold the session lock across role setup and Alembic on its own connection.
            await db.execute(text("SELECT pg_advisory_lock(30200, 60)"))
            if not await db.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = 'lk_app'")):
                await db.execute(text("CREATE ROLE lk_app LOGIN"))
            password_sql = await db.scalar(
                text("SELECT format('ALTER ROLE lk_app PASSWORD %L', CAST(:pw AS text))"),
                {"pw": app["password"]},
            )
            await db.execute(text(str(password_sql)))
            await db.execute(text("GRANT CONNECT ON DATABASE librekitchen TO lk_app"))
            await db.execute(text("GRANT USAGE, CREATE ON SCHEMA public TO lk_app"))
            await db.commit()
            cfg = Config("alembic.ini")
            cfg.attributes["database_url"] = database_url(app, host)
            try:
                await asyncio.to_thread(command.upgrade, cfg, "head")
            finally:
                await db.execute(text("SELECT pg_advisory_unlock(30200, 60)"))
    finally:
        await engine.dispose()


def migrate_handler(event: Json, context: Any) -> Json:
    app = json.loads(read_secret(os.environ["DATABASE_SECRET_ARN"]))
    master = json.loads(read_secret(os.environ["MASTER_SECRET_ARN"]))
    host = os.environ["DB_HOST"]
    if app["username"] != "lk_app":
        raise ValueError("Unexpected application database principal")
    asyncio.run(migrate_database(master, app, host))
    return {"migrated": True}
