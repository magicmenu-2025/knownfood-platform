"""Normalize read-only device gateway observations. Setpoints cannot prove a cook."""

import math
import re
from typing import Literal
from uuid import UUID, uuid5

from pydantic import Field, model_validator

from app.db.models import Json
from app.services.dag_models import InputModel, canonical_json
from openfood_schemas.ops import KitchenOpsV1, TelemetryEvent


class Reading(InputModel):
    twin_id: UUID
    sensor_id: str = Field(pattern=r"^[a-zA-Z0-9_.:-]{1,128}$")
    measurement: Literal["core", "chamber", "cabinet"]
    protocol: Literal["OPC_UA_30200", "NAFEM_NDP", "MATTER_1_3", "MQTT_PROBE"]
    event: TelemetryEvent

    @model_validator(mode="after")
    def check_event(self) -> "Reading":
        KitchenOpsV1.model_validate(self.event.model_dump(mode="json"))
        if (
            self.event.metric != "TEMPERATURE"
            or self.event.unit != "Cel"
            or not (-273.15 <= self.event.value <= 1000)
        ):
            raise ValueError("Expected measured Celsius temperature")
        if self.measurement == "core" and self.protocol not in {"OPC_UA_30200", "MQTT_PROBE"}:
            raise ValueError("A food probe is required for core temperature")
        return self


def normalize(twin_id: UUID, raw: Json) -> Reading:
    protocol = raw["protocol"]
    if protocol == "OPC_UA_30200":
        match = re.fullmatch(
            r"Actual(InternalCoreTemperature|ExternalCoreTemperature|TemperatureChamber)_[1-9][0-9]*",
            raw["browse_name"],
        )
        if not match or raw.get("status", "Good") != "Good":
            raise ValueError("Expected a good OPC UA measured temperature")
        kind = "chamber" if match[1] == "TemperatureChamber" else "core"
        value = raw["value"]
    elif protocol == "NAFEM_NDP":
        if (
            raw["equipment_type"] not in {"BLAST_CHILLER", "HOLD_CABINET"}
            or raw["point"] != "cabinet_temperature"
        ):
            raise ValueError("Unsupported decoded NDP point")
        kind, value = "cabinet", raw["value"]
        if raw["unit"] == "F":
            value = (value - 32) * 5 / 9
        elif raw["unit"] != "C":
            raise ValueError("Unknown NDP unit")
    elif protocol == "MATTER_1_3":
        if raw["cluster"] != "TemperatureMeasurement" or raw["attribute"] != "MeasuredValue":
            raise ValueError("Expected a measured Matter attribute")
        kind, value = "chamber", raw["value"] / 100
    elif protocol == "MQTT_PROBE":
        kind, value = "core", raw["core_temp_c"]
    else:
        raise ValueError("Unsupported protocol")
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Invalid temperature")
    run_id = UUID(str(raw["run_graph_id"]))
    event = {
        "type": "TELEMETRY_EVENT",
        "run_graph_id": f"lk:run:{run_id}",
        "node_id": raw["node_id"],
        "station_id": raw["station_id"],
        "observed_at": raw["observed_at"],
        "metric": "TEMPERATURE",
        "unit": "Cel",
        "value": value,
        "telemetry_event_id": raw.get("event_id")
        or str(
            uuid5(
                run_id,
                canonical_json(
                    [
                        str(twin_id),
                        raw["sensor_id"],
                        raw["node_id"],
                        raw["observed_at"],
                        kind,
                        protocol,
                    ]
                ),
            )
        ),
    }
    return Reading.model_validate(
        {
            "twin_id": twin_id,
            "sensor_id": raw["sensor_id"],
            "measurement": kind,
            "protocol": protocol,
            "event": event,
        }
    )
