"""Translate a model's culinary decisions into the versioned graph contract."""

import re
from typing import Annotated

from pydantic import Field

from services.physics.gate import Dag, Parameters
from services.physics.models import Payload
from services.physics.operations import WINDOWS

Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100)]


class Ingredient(Payload):
    id: Slug
    fdc_id: str | None = None
    grams: float | None = Field(None, gt=0, le=1000000)


class Step(Payload):
    id: Slug
    uo: int = Field(ge=1, le=30)
    inputs: list[Slug] = Field(min_length=1, max_length=32)
    control_value: float | None = None
    completion_gate: str | None = Field(None, max_length=500)
    conditions: Parameters = Field(default_factory=Parameters)


class Blueprint(Payload):
    slug: Slug
    ingredients: list[Ingredient] = Field(min_length=1, max_length=50)
    steps: list[Step] = Field(min_length=1, max_length=60)
    serve_inputs: list[Slug] = Field(min_length=1, max_length=30)
    servings: int = Field(ge=1, le=100)

    def compile(self) -> Dag:
        nodes = []
        edges = []
        for ingredient in self.ingredients:
            concept = (
                "fdc-" + ingredient.fdc_id
                if ingredient.fdc_id and re.fullmatch(r"[0-9]+", ingredient.fdc_id)
                else "unresolved-" + ingredient.id
            )
            nodes.append(
                dict(
                    node_id=ingredient.id,
                    type="INGREDIENT",
                    concept_uri="kf:concept:" + concept,
                    quantity=ingredient.grams,
                    si_unit="g",
                )
            )
        for step in self.steps:
            unit = f"UO-{step.uo:02}"
            params = step.conditions.model_dump(exclude_none=True)
            if step.control_value is not None:
                params["controls"] = {WINDOWS[unit].parameter: step.control_value}
                if WINDOWS[unit].parameter == "floor_load_pct":
                    params["pan_floor_occupancy_pct"] = step.control_value
            if step.completion_gate:
                params["completion_gate"] = step.completion_gate
            operation, capability = {
                5: ("CUT", "MANUAL_PREP"),
                11: ("COOK", "DRY_HEAT"),
                12: ("COOK", "DRY_HEAT"),
                13: ("COOK", "DRY_HEAT"),
                17: ("COOK", "STEAM"),
                22: ("MIX", "MIX"),
                24: ("MIX", "MIX"),
                27: ("HOLD", "MANUAL_PREP"),
                28: ("PORTION", "MANUAL_PREP"),
                29: ("BLEND", "BLEND"),
            }.get(step.uo, ("MIX", "MANUAL_PREP") if step.uo <= 4 else ("COOK", "INDUCTION"))
            nodes.append(
                dict(
                    node_id=step.id,
                    type="PROCESS",
                    operation=operation,
                    hardware_capability=capability,
                    params=params,
                    uo_id=unit,
                    process_spec_ref=f"kf:spec:kps-{3200 + step.uo}",
                )
            )
            edges.extend(
                dict(from_node_id=src, to_node_id=step.id, type="PRECEDES") for src in step.inputs
            )
        nodes.append(
            dict(
                node_id="serve",
                type="CONSUMPTION",
                service_mode="IMMEDIATE",
                servings=self.servings,
            )
        )
        edges.extend(
            dict(from_node_id=src, to_node_id="serve", type="PRECEDES") for src in self.serve_inputs
        )
        return Dag.model_validate(
            dict(dag_id=f"kf:dag:{self.slug}@0.1.0", nodes=nodes, edges=edges)
        )
