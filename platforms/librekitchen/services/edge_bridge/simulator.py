import argparse
import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import aiomqtt

from app.db.models import Json


def thermal_ramp(run: UUID, node: str, station: str, start: datetime) -> Iterator[tuple[int, Json]]:
    for seconds, temp in enumerate((20, 38, 56, 74.6, 74.6, 74.6, 74.6, 74.6)):
        offset = seconds * 5
        common = {
            "run_graph_id": str(run),
            "node_id": node,
            "station_id": station,
            "observed_at": (start + timedelta(seconds=offset)).isoformat(),
        }
        yield (
            offset,
            {
                **common,
                "protocol": "OPC_UA_30200",
                "browse_name": "ActualTemperatureChamber_1",
                "value": temp,
                "sensor_id": "oven-chamber",
            },
        )
        yield (
            offset,
            {**common, "protocol": "MQTT_PROBE", "core_temp_c": temp, "sensor_id": "wireless-core"},
        )


async def simulate(twin: UUID, run: UUID, node: str, station: str, broker: str, port: int) -> None:
    async with aiomqtt.Client(broker, port=port) as client:
        clock = asyncio.get_running_loop()
        started = clock.time()
        for offset, raw in thermal_ramp(run, node, station, datetime.now(UTC)):
            await asyncio.sleep(max(0, started + offset - clock.time()))
            await client.publish(f"librekitchen/{twin}/telemetry", json.dumps(raw), qos=1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("twin", type=UUID)
    parser.add_argument("run", type=UUID)
    parser.add_argument("node")
    parser.add_argument("station")
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1883)
    args = parser.parse_args()
    asyncio.run(simulate(args.twin, args.run, args.node, args.station, args.broker, args.port))
