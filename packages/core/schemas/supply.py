import json
from functools import cache
from importlib.resources import files
from typing import Annotated, Any, ClassVar, Literal, Self

from jsonschema import Draft202012Validator
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    GetJsonSchemaHandler,
    RootModel,
    model_validator,
)
from pydantic_core import CoreSchema

from packages.core.models.base import JSONDict

LOT_CODE_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
SKU_PATTERN = r"^kf:sku:[a-z0-9]+(?:-[a-z0-9]+)*$"
CONCEPT_PATTERN = r"^kf:concept:[a-z0-9]+(?:-[a-z0-9]+)*$"
IDENTIFIER_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"


@cache
def _validator(name: str) -> Draft202012Validator:
    path = files(__package__).joinpath("openfood_v1", f"{name}.v1.json")
    schema = json.loads(path.read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def _inline_refs(value: Any, definitions: JSONDict) -> Any:
    """Inline the local references so they resolve inside an OpenAPI component."""
    if isinstance(value, list):
        return [_inline_refs(item, definitions) for item in value]
    if not isinstance(value, dict):
        return value
    if "$ref" in value:
        return _inline_refs(definitions[value["$ref"].removeprefix("#/$defs/")], definitions)
    return {key: _inline_refs(item, definitions) for key, item in value.items()}


class OpenFoodPayload(RootModel[JSONDict]):
    contract: ClassVar[str]

    @model_validator(mode="after")
    def validate_wire_contract(self) -> Self:
        error = next(_validator(self.contract).iter_errors(self.root), None)
        if error is not None:
            raise ValueError(f"{error.json_path}: {error.message}")
        return self

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JSONDict:
        schema = _validator(cls.contract).schema
        if not isinstance(schema, dict):
            raise TypeError("OpenFood contracts must be object schemas")
        body = {
            key: value for key, value in schema.items() if key not in {"$schema", "$id", "$defs"}
        }
        result: JSONDict = _inline_refs(body, schema["$defs"])
        return result


class SupplierOfferV1(OpenFoodPayload):
    contract = "offer"


class TraceabilityEventV1(OpenFoodPayload):
    contract = "traceability"


Count = Annotated[int, Field(strict=True, ge=0, le=9_007_199_254_740_991)]
Channel = Literal["BROADLINE_WHOLESALE", "LOCAL_PRODUCER_LOT", "RETAIL_SINGLE_UNIT"]


class OfferSearch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_sku_uri: Annotated[str, Field(pattern=SKU_PATTERN)] | None = None
    ingredient_concept_uri: Annotated[str, Field(pattern=CONCEPT_PATTERN)] | None = None
    channel_type: Channel | None = None
    seller_id: Annotated[str, Field(pattern=IDENTIFIER_PATTERN)] | None = None
    fulfillment_carrier_id: Annotated[str, Field(pattern=IDENTIFIER_PATTERN)] | None = None
    si_unit: Literal["g", "ml", "each"] | None = None
    country_code: Annotated[str, Field(pattern=r"^[A-Z]{2}$")] | None = None
    region_code: Annotated[str, Field(pattern=r"^[A-Z]{2}-[A-Z0-9]{1,3}$")] | None = None
    postal_code: Annotated[str, Field(pattern=r"^[A-Z0-9]{1,10}$")] | None = None
    order_units: Annotated[Count, Field(ge=1)] | None = None
    max_lead_time_minutes: Count | None = None
    available_at: AwareDatetime | None = None
    limit: Annotated[int, Field(strict=True, ge=1, le=100)] = 50


class OfferSearchResult(BaseModel):
    results: list[SupplierOfferV1]


class TraceabilityLot(BaseModel):
    traceability_lot_code: str
    events: list[TraceabilityEventV1]
