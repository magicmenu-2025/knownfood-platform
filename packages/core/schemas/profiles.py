"""JSONB profiles. Missing label values are unknown, including nutrients and pack counts."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from packages.core.enums import PricingUOM


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True, allow_inf_nan=False)


Amount = Annotated[float, Field(ge=0)]
Positive = Annotated[float, Field(gt=0)]
Count = Annotated[int, Field(gt=0)]
Confidence = Annotated[float, Field(ge=0, le=1)]
Text = Annotated[str, Field(min_length=1, pattern=r"\S")]


def normalize_unit(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


ServingUnit = Annotated[Literal["g", "ml", "ea"], BeforeValidator(normalize_unit)]


class Serving(Contract):
    quantity: Positive
    unit: ServingUnit


class ConsumerUnit(Contract):
    serving: Serving | None = None


class InnerPack(Contract):
    consumer_units_per_inner: Count | None = None
    consumer_unit: ConsumerUnit | None = None


class Case(Contract):
    inner_packs_per_case: Count | None = None
    inner_pack: InnerPack | None = None


class PackagingHierarchy(Contract):
    case: Case | None = None
    pack_string_raw: Text | None = None
    pricing_uom: PricingUOM | None = None
    sales_uom: Text | None = None
    each_uom: Text | None = None
    is_catch_weight: bool | None = None
    gross_weight_lb: Amount | None = None
    net_weight_lb: Amount | None = None
    servings_per_inner_unit: Positive | None = None
    servings_per_case: Positive | None = None

    @model_validator(mode="after")
    def check_weights(self) -> Self:
        if self.net_weight_lb is not None and self.gross_weight_lb is not None:
            if self.net_weight_lb > self.gross_weight_lb:
                raise ValueError("net weight exceeds gross weight")
        return self


class StorageProfile(Contract):
    zone: Literal["ambient", "refrigerated", "frozen"] | None = None
    temp_min_f: float | None = None
    temp_max_f: float | None = None
    handling_flags: list[Text] = Field(default_factory=list)
    raw_label: str | None = None
    confidence: Confidence | None = None

    @model_validator(mode="after")
    def check_temperatures(self) -> Self:
        if self.temp_min_f is not None and self.temp_max_f is not None:
            if self.temp_min_f > self.temp_max_f:
                raise ValueError("minimum storage temperature exceeds maximum")
        return self


class Nutrients(Contract):
    # Shared names and units match MagicMenu NutritionInfo. Omitted values stay unknown.
    calories: Amount | None = None
    protein_g: Amount | None = None
    carbs_g: Amount | None = None
    fat_g: Amount | None = None
    fiber_g: Amount | None = None
    sodium_mg: Amount | None = None
    saturated_fat_g: Amount | None = None
    trans_fat_g: Amount | None = None
    cholesterol_mg: Amount | None = None
    total_sugars_g: Amount | None = None
    added_sugars_g: Amount | None = None
    potassium_mg: Amount | None = None
    phosphorus_mg: Amount | None = None
    calcium_mg: Amount | None = None
    iron_mg: Amount | None = None
    vitamin_d_mcg: Amount | None = None


class NutritionProfile(Contract):
    per_serving: Nutrients = Field(default_factory=Nutrients)
    per_100g: Nutrients = Field(default_factory=Nutrients)
    anomaly_flags: list[Text] = Field(default_factory=list)
