"""Intersect constraints while retaining bound provenance only in the private snapshot."""

from typing import Annotated, Literal, Self

from pydantic import Field, field_validator, model_validator

from app.db.models import DietProtocol, Json
from app.services.dag_models import InputModel
from openfood_schemas.persona import (
    AdditiveCode,
    CulturalLaw,
    DrugNutrientFlag,
    FlourishingGoal,
    Iddsi,
    Nutrient,
    PersonaAllergy,
    ReheatCapability,
)

Additive = (
    AdditiveCode
    | Literal[
        "trans_fat",
        "hfcs",
        "artificial_sweeteners",
        "phosphate_additives",
        "potassium_chloride",
        "synthetic_emulsifiers",
    ]
)
NutrientKey = Nutrient | Literal["omega3_mg"]
Nonnegative = Annotated[float, Field(ge=0)]


class Limit(InputModel):
    minimum: Nonnegative | None = None
    maximum: Nonnegative | None = None

    @model_validator(mode="after")
    def require_bound(self) -> Self:
        if self.minimum is None and self.maximum is None:
            raise ValueError("A nutrient limit requires a bound")
        return self


class Rules(InputModel):
    per_meal_nutrient_envelope: dict[NutrientKey, Limit] = Field(default_factory=dict)
    daily_nutrient_envelope: dict[NutrientKey, Limit] = Field(default_factory=dict)
    allergies: list[PersonaAllergy] = Field(default_factory=list)
    banned_additives: list[Additive] = Field(default_factory=list)
    iddsi: Iddsi | None = None
    dietary_laws: list[CulturalLaw] = Field(default_factory=list)
    reheat_equipment: list[ReheatCapability] = Field(default_factory=list)
    drug_nutrient_flags: list[DrugNutrientFlag] = Field(default_factory=list)
    max_upf_score: Annotated[int, Field(ge=1, le=4)] | None = None
    min_unique_plants_per_meal: Annotated[int, Field(ge=1)] | None = None
    min_unique_plants_per_week: Annotated[int, Field(ge=1)] | None = None
    max_glycemic_load_per_meal: Nonnegative | None = None

    @field_validator("reheat_equipment", mode="before")
    @classmethod
    def reheat_names(cls, value: object) -> object:
        if value == "microwave_only":
            return ["MICROWAVE"]
        if isinstance(value, list):
            return ["MICROWAVE" if item == "microwave_only" else item for item in value]
        return value


class ConstraintConflict(InputModel):
    nutrient: NutrientKey
    min_source: str
    min_value: float
    max_source: str
    max_value: float
    unit: str


class CompiledConstraintEnvelope(Rules):
    conflicts: list[ConstraintConflict] = Field(default_factory=list)
    review_reasons: list[str] = Field(default_factory=list)


def merge_rules(sources: list[tuple[str, Rules]]) -> CompiledConstraintEnvelope:
    result = CompiledConstraintEnvelope()
    allergies: dict[str, bool] = {}
    texture: Json = {}
    equipment: set[ReheatCapability] | None = None
    for field in ("per_meal_nutrient_envelope", "daily_nutrient_envelope"):
        bounds: dict[NutrientKey, Limit] = {}
        origins: dict[tuple[str, str], str] = {}
        for source, rules in sources:
            for nutrient, limit in getattr(rules, field).items():
                merged = bounds.setdefault(nutrient, limit.model_copy())
                for side, better in (("minimum", max), ("maximum", min)):
                    value = getattr(limit, side)
                    current = getattr(merged, side)
                    if value is not None and (
                        (nutrient, side) not in origins or current != better(current, value)
                    ):
                        setattr(merged, side, value)
                        origins[nutrient, side] = source
        for nutrient, limit in bounds.items():
            lo, hi = limit.minimum, limit.maximum
            if lo is not None and hi is not None and lo > hi:
                result.conflicts.append(
                    ConstraintConflict(
                        nutrient=nutrient,
                        min_source=origins[nutrient, "minimum"],
                        min_value=lo,
                        max_source=origins[nutrient, "maximum"],
                        max_value=hi,
                        unit=nutrient.rsplit("_", 1)[-1] if nutrient != "calories" else "kcal",
                    )
                )
        setattr(result, field, bounds)

    for _, rules in sources:
        for allergy in rules.allergies:
            key = allergy.allergen.value
            allergies[key] = allergies.get(key, False) or allergy.cross_contact_zero
        for additive in rules.banned_additives:
            if additive not in result.banned_additives:
                result.banned_additives.append(additive)
        result.dietary_laws = sorted(set(result.dietary_laws + rules.dietary_laws))
        if rules.reheat_equipment:
            allowed = set(rules.reheat_equipment)
            equipment = allowed if equipment is None else equipment & allowed
        if rules.drug_nutrient_flags:
            result.review_reasons = ["drug_nutrient_review"]
        if rules.iddsi:
            for key, level in rules.iddsi.model_dump(mode="json", exclude_none=True).items():
                # More restrictive foods are softer, more restrictive drinks thicker.
                strictest = min if key == "food_level" else max
                texture[key] = strictest(
                    (texture.get(key, level), level),
                    key=lambda n: 6.5 if n == "regular_easy_to_chew" else n,
                )
        for field, strict in (
            ("max_upf_score", min),
            ("min_unique_plants_per_meal", max),
            ("min_unique_plants_per_week", max),
            ("max_glycemic_load_per_meal", min),
        ):
            value = getattr(rules, field)
            if value is not None:
                current = getattr(result, field)
                setattr(result, field, value if current is None else strict(current, value))
    result.allergies = [
        PersonaAllergy.model_validate({"allergen": k, "cross_contact_zero": v})
        for k, v in sorted(allergies.items())
    ]
    if equipment is not None:
        result.reheat_equipment = sorted(equipment)
        if not equipment:
            result.review_reasons.append("incompatible_reheat_requirements")
    if texture:
        result.iddsi = Iddsi.model_validate(texture)
    return result


def compile_constraints(
    safety: Rules,
    diets: list[DietProtocol],
    goals: list[FlourishingGoal],
    household_laws: list[CulturalLaw],
) -> CompiledConstraintEnvelope:
    sources = [("safety_boundaries", safety), ("household", Rules(dietary_laws=household_laws))]
    sources.extend((d.canonical_uri, Rules.model_validate(d.rules_jsonb)) for d in diets)
    for goal in goals:
        if goal.target is None:
            continue
        rule: Json
        if goal.goal == "PLANT_DIVERSITY":
            rule = {"min_unique_plants_per_meal": goal.target}
        elif goal.goal == "GLYCEMIC_BALANCE":
            rule = {"max_glycemic_load_per_meal": goal.target}
        else:
            name = "fiber_g" if goal.goal == "FIBER" else "protein_g"
            rule = {"per_meal_nutrient_envelope": {name: {"minimum": goal.target}}}
        sources.append(("flourishing_goals", Rules.model_validate(rule)))
    return merge_rules(sources)
