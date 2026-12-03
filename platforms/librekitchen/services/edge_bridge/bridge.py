"""MQTT gateway and durable FIFO HTTP relay. Run with python -m services.edge_bridge.bridge."""

import argparse
import asyncio
import json
import logging
import os
import sqlite3
from pathlib import Path
from uuid import UUID

import aiomqtt
import httpx
from pydantic import ValidationError

from services.edge_bridge.adapters import normalize

LOG = logging.getLogger(__name__)


class Spool:
    def __init__(self, path: Path) -> None:
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS messages (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL, rejection INTEGER)""")
        self.lock = asyncio.Lock()

    def append(self, payload: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO messages(payload) VALUES (?)", (payload,))

    async def flush(self, client: httpx.AsyncClient) -> int:
        sent = 0
        async with self.lock:
            while row := self.db.execute(
                "SELECT seq,payload FROM messages WHERE rejection IS NULL ORDER BY seq LIMIT 1"
            ).fetchone():
                try:
                    result = await client.post(
                        "/v1/telemetry/ingest",
                        content=row[1],
                        headers={"Content-Type": "application/json"},
                    )
                except httpx.RequestError:
                    break
                if result.is_success:
                    with self.db:
                        self.db.execute("DELETE FROM messages WHERE seq=?", (row[0],))
                    sent += 1
                elif result.status_code in (400, 404, 409, 422):
                    # Keep rejected samples for inspection and continue draining.
                    with self.db:
                        self.db.execute(
                            "UPDATE messages SET rejection=? WHERE seq=?",
                            (result.status_code, row[0]),
                        )
                    LOG.warning("Quarantined spool entry %d (HTTP %d)", row[0], result.status_code)
                else:
                    break
        return sent

    def close(self) -> None:
        self.db.close()


async def listen(spool: Spool, host: str, port: int, identifier: str) -> None:
    while True:
        try:
            async with aiomqtt.Client(
                host, port=port, identifier=identifier, clean_session=False
            ) as mqtt:
                await mqtt.subscribe("librekitchen/+/telemetry", qos=1)
                async for message in mqtt.messages:
                    try:
                        twin_id = UUID(str(message.topic).split("/")[1])
                        reading = normalize(twin_id, json.loads(message.payload))
                    except (ValueError, ValidationError, TypeError, KeyError, IndexError):
                        LOG.warning("Rejected malformed gateway observation")
                        continue
                    spool.append(reading.model_dump_json())
        except aiomqtt.MqttError:
            await asyncio.sleep(2)


async def relay(spool: Spool, client: httpx.AsyncClient) -> None:
    while True:
        await spool.flush(client)
        await asyncio.sleep(1)


async def run(path: Path, host: str, port: int, api: str, identifier: str) -> None:
    spool = Spool(path)
    try:
        async with httpx.AsyncClient(
            base_url=api, headers={"X-API-Key": os.environ["EDGE_API_KEY"]}
        ) as client:
            async with asyncio.TaskGroup() as tasks:
                tasks.create_task(listen(spool, host, port, identifier))
                tasks.create_task(relay(spool, client))
    finally:
        spool.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--spool", type=Path, default=Path("edge-spool.sqlite"))
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--client-id", default="librekitchen-edge")
    args = parser.parse_args()
    asyncio.run(run(args.spool, args.broker, args.port, args.api, args.client_id))
