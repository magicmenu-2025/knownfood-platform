from typing import Annotated, Literal, Self
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, Field, model_validator

from app.db.models import Json, KitchenTwin
from app.services.dag_models import POSITIVE, SLUG_PATTERN, InputModel
from openfood_schemas.ops import HardwareCapability, KitchenOpsV1
from openfood_schemas.persona import Allergen
from openfood_schemas.product import SiUnit

Name = Annotated[str, Field(pattern=SLUG_PATTERN, max_length=100)]
Pricing = Literal["ZERO_GUEST_FEE", "HYBRID_SPLIT", "PREPAID_EXPERIENCE"]
FEES = {"ZERO_GUEST_FEE": (0, 1200), "HYBRID_SPLIT": (700, 500), "PREPAID_EXPERIENCE": (1400, 0)}


class Zone(InputModel):
    zone_id: Name
    name: Annotated[str, Field(min_length=1, max_length=200)]
    allergen_isolated: bool = False
    certified_free_from: set[Allergen] = Field(default_factory=set)


class Equipment(InputModel):
    station_id: Name
    zone_id: Name
    capabilities: list[HardwareCapability] = Field(min_length=1)
    max_batch_mass_g: POSITIVE
    capacity: Annotated[int, Field(ge=1, le=1000)] = 1


class Lot(InputModel):
    lot_id: Name
    concept_uri: Annotated[str, Field(pattern=r"^kf:concept:[a-z0-9-]+$")]
    quantity_si: Annotated[float, Field(ge=0)]
    unit_si: SiUnit
    certified_free_from: set[Allergen] = Field(default_factory=set)
    certifications: set[str] = Field(default_factory=set)
    additives: set[str] | None = None
    upf_score: Annotated[int, Field(ge=1, le=4)] | None = None
    dietary_laws: set[str] = Field(default_factory=set)


def required_capability(step: Json) -> str:
    reheat = step.get("reheat_equipment")
    if reheat:
        translated = {
            "microwave_only": "MICROWAVE",
            "OVEN": "DRY_HEAT",
            "STOVETOP": "INDUCTION",
            "NONE": "MANUAL_PREP",
        }
        return translated.get(reheat, str(reheat))
    return str(step.get("hardware_capability", "MANUAL_PREP"))


class Geo(InputModel):
    time_zone: str
    corridor: Name
    country_code: Annotated[str, Field(pattern="^[A-Z]{2}$")]
    region_code: Annotated[str, Field(pattern="^[A-Z]{2}-[A-Z0-9]{1,3}$")]
    postal_code: Annotated[str, Field(pattern="^[A-Z0-9]{1,10}$")]


class Inventory(InputModel):
    inventory: list[Lot]

    @model_validator(mode="after")
    def distinct_lots(self) -> Self:
        if len({lot.lot_id for lot in self.inventory}) != len(self.inventory):
            raise ValueError("Duplicate inventory lot")
        return self


class TwinInput(Inventory):
    name: Annotated[str, Field(min_length=1, max_length=200)]
    kitchen_type: Annotated[str, Field(min_length=1, max_length=80)]
    gln: Annotated[str, Field(pattern=r"^[0-9]{13}$")]
    geo: Geo
    zones: list[Zone] = Field(min_length=1)
    equipment: list[Equipment] = Field(min_length=1)

    @model_validator(mode="after")
    def topology(self) -> Self:
        try:
            ZoneInfo(self.geo.time_zone)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError("Unknown time zone") from exc
        zones = {z.zone_id for z in self.zones}
        if len(zones) != len(self.zones) or any(e.zone_id not in zones for e in self.equipment):
            raise ValueError("Invalid station zone")
        if len({e.station_id for e in self.equipment}) != len(self.equipment):
            raise ValueError("Duplicate station")
        return self

    def record(self, owner_id: UUID, twin_id: UUID) -> KitchenTwin:
        data = self.model_dump(mode="json")
        return KitchenTwin(
            id=twin_id,
            owner_id=owner_id,
            name=self.name,
            gln=self.gln,
            kitchen_type=self.kitchen_type,
            **{k + "_jsonb": data[k] for k in ("geo", "zones", "equipment", "inventory")},
        )


def twin_wire(twin: KitchenTwin) -> Json:
    wire = {
        "type": "KITCHEN_TWIN",
        "kitchen_twin_id": f"lk:twin:{twin.id}",
        "name": twin.name,
        "time_zone": twin.geo_jsonb["time_zone"],
        "stations": [
            {k: e[k] for k in ("station_id", "capacity", "capabilities")}
            for e in twin.equipment_jsonb
        ],
    }
    KitchenOpsV1.model_validate(wire)
    return wire


class Reservation(InputModel):
    reservation_ref: Annotated[str, Field(min_length=1, max_length=128)]
    party_size: Annotated[int, Field(ge=1)]
    due_at: AwareDatetime
    pricing_model: Pricing


class Order(InputModel):
    order_id: Annotated[str, Field(pattern="^[A-Za-z0-9-]{1,80}$")]
    dag_revision_id: UUID
    token: Annotated[str, Field(min_length=1, max_length=131072)]
    servings: POSITIVE = 1
    lead_time_budget_minutes: Annotated[int, Field(ge=0, le=43200)] = 2880
    reservation: Reservation | None = None


class RunInput(InputModel):
    twin_id: UUID
    orders: list[Order] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique_orders(self) -> Self:
        if len({o.order_id for o in self.orders}) != len(self.orders):
            raise ValueError("Duplicate order ID")
        return self
