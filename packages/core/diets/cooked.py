"""Calculate edible output along material edges of a dag/v1.1 graph."""

from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from math import isfinite

from pydantic import Field

from packages.core.diets.evaluator import FODMAP_CLASSES, MealFacts
from packages.core.kitchen.retention_engine import retained
from packages.core.kitchen.yield_calculator import cooked_mass
from packages.core.models.base import JSONDict
from packages.core.schemas.profiles import Amount, Contract, Positive, Text
from services.physics.gate import Dag


class IngredientMeasurement(Contract):
    source: Text
    per_100g: dict[str, Amount | None]
    mass_g: Positive | None = None
    ingredient_statement_raw: str | None = None
    concept_uri: Text


class ProcessMeasurement(Contract):
    source: Text
    output_mass_g: Positive | None = None
    yield_ndb: str | None = None
    yield_method: str | None = None
    retention_code: str | None = None
    absorbed_oil_g: Amount | None = None
    retained_before_oil: dict[str, Amount | None] = Field(default_factory=dict)


class CookingEvidence(Contract):
    ingredients: dict[str, IngredientMeasurement] = Field(default_factory=dict)
    processes: dict[str, ProcessMeasurement] = Field(default_factory=dict)
    meal: MealFacts = Field(default_factory=MealFacts)


def cooked_facts(
    dag_json: JSONDict, evidence: CookingEvidence
) -> tuple[MealFacts, JSONDict, list[str], list[str]]:
    dag = Dag.model_validate(dag_json)
    nodes = {n.node_id: n for n in dag.nodes}
    parents: dict[str, list[str]] = defaultdict(list)
    dependencies: dict[str, list[str]] = {k: [] for k in nodes}
    for edge in dag.edges:
        if edge.type == "SUBSTITUTE":
            raise ValueError("Choose one substitution branch before nutritional evaluation")
        dependencies[edge.to_node_id].append(edge.from_node_id)
        if edge.carries_mass and edge.type == "PRECEDES":
            parents[edge.to_node_id].append(edge.from_node_id)
    order = list(TopologicalSorter(dependencies).static_order())
    counts = Counter(k for sources in parents.values() for k in sources)
    if any(n > 1 for n in counts.values()):
        raise ValueError("Portion split requires separate measured ingredient quantities")
    sinks = [n for n in dag.nodes if n.type == "CONSUMPTION"]
    if len(sinks) != 1 or any(counts[n.node_id] == 0 for n in dag.nodes if n.type != "CONSUMPTION"):
        raise ValueError("Every material branch must reach one consumption node")
    sink = sinks[0]
    servings = (sink.model_extra or {}).get("servings")
    if (
        isinstance(servings, bool)
        or not isinstance(servings, (float, int))
        or not isfinite(servings)
        or servings <= 0
    ):
        raise ValueError("A positive measured serving count is required")
    trace: list[str] = []
    missing: list[str] = []
    mass: dict[str, float | None] = {}
    amounts: dict[str, dict[str, float | None]] = {}
    labels = []
    deep_fried = False
    for key in order:
        node = nodes[key]
        if node.type == "SUB_RECIPE":
            raise ValueError("Expand versioned sub-recipe before evaluation")
        if node.type == "INGREDIENT":
            record = evidence.ingredients.get(key)
            if record and record.concept_uri != (node.model_extra or {}).get("concept_uri"):
                raise ValueError(f"{key}: measurement references a different ingredient")
            grams = node.quantity if node.si_unit == "g" else record.mass_g if record else None
            mass[key] = grams
            vals = record.per_100g if record else {}
            amounts[key] = {
                k: None if v is None or grams is None else v * grams / 100 for k, v in vals.items()
            }
            if not record or grams is None or not vals:
                missing.append(key + ": ingredient mass or composition")
            labels.append(record.ingredient_statement_raw if record else None)
            trace.append(
                f"{key}: {vals} per 100 g × {grams} / 100; source {record.source if record else None}"
            )
            continue
        incoming = parents[key]
        if not incoming:
            raise ValueError(f"{key}: missing material input")
        raw_mass = (
            None if any(mass[i] is None for i in incoming) else sum(mass[i] or 0 for i in incoming)
        )
        merged = {}
        for nutrient in sorted({k for i in incoming for k in amounts[i]}):
            values = [amounts[i].get(nutrient) for i in incoming]
            merged[nutrient] = (
                sum(v for v in values if v is not None) if None not in values else None
            )
        mass[key], amounts[key] = raw_mass, merged
        if node.type == "CONSUMPTION":
            continue
        record_p = evidence.processes.get(key)
        thermal = node.uo_id in {
            "UO-06",
            "UO-07",
            "UO-08",
            "UO-09",
            "UO-10",
            "UO-11",
            "UO-12",
            "UO-13",
            "UO-14",
            "UO-15",
            "UO-16",
            "UO-17",
            "UO-18",
            "UO-20",
        }
        if not node.uo_id:
            missing.append(key + ": unknown process")
            amounts[key] = {k: None for k in merged}
            mass[key] = None
            continue
        if thermal or node.yield_factor is not None or node.output_mass_g is not None or record_p:
            mass[key], eq = cooked_mass(
                raw_mass,
                measured_g=record_p.output_mass_g
                if record_p and record_p.output_mass_g
                else node.output_mass_g,
                factor=node.yield_factor,
                ndb=record_p.yield_ndb if record_p else None,
                method=record_p.yield_method if record_p else None,
            )
            trace.append(f"{key} ({node.uo_id}): {eq} = {mass[key]} g")
        if record_p:
            trace.append(f"{key}: process evidence {record_p.source}")
        if thermal:
            for nutrient in merged:
                value, eq = retained(
                    nutrient,
                    merged[nutrient],
                    record_p.retention_code if record_p else None,
                    node.uo_id == "UO-20",
                )
                amounts[key][nutrient] = value
                trace.append(f"{key}: {eq} = {value}")
        if node.uo_id == "UO-10":
            deep_fried = True
            oil = record_p.absorbed_oil_g if record_p else None
            # Adding oil never recovers an unmeasured pre-existing fat mass.
            for nutrient, mult in (("total_fat_g", 1), ("energy_kcal", 9)):
                prior = record_p.retained_before_oil.get(nutrient) if record_p else None
                amounts[key][nutrient] = (
                    None if prior is None or oil is None else prior + oil * mult
                )
            trace.append(f"{key}: absorbed oil {oil} g; energy contribution 9 kcal/g")
        if mass[key] is None:
            missing.append(key + ": cooked mass or matching R2 yield")
    final_mass = mass[sink.node_id]
    per_serving = {k: None if v is None else v / servings for k, v in amounts[sink.node_id].items()}
    per_100g = {
        k: None if not final_mass or v is None else v * 100 / final_mass
        for k, v in amounts[sink.node_id].items()
    }
    if per_100g.get("energy_kcal") is not None:
        per_serving["energy_density_kcal_per_g"] = (per_100g["energy_kcal"] or 0) / 100
    if per_100g.get("gluten_mg") is not None:
        per_serving["gluten_ppm"] = (per_100g["gluten_mg"] or 0) * 10
    trace.append(
        f"Cooked totals {amounts[sink.node_id]} / {servings} servings, edible mass {final_mass} g"
    )
    measured_fodmaps = evidence.meal.fodmap_servings if evidence.meal.source else []
    if not measured_fodmaps and any(k + "_g" in per_serving for k in FODMAP_CLASSES):
        measured_fodmaps = [{k: per_serving.get(k + "_g") for k in FODMAP_CLASSES}]
    facts = evidence.meal.model_copy(
        update={
            "nutrients": per_serving,
            "fodmap_servings": measured_fodmaps,
            "texture_tests": evidence.meal.texture_tests if evidence.meal.source else {},
            "ingredient_statement_raw": ", ".join(str(s) for s in labels) if all(labels) else None,
            "ingredient_names": [s for s in labels if s],
            "source": evidence.meal.source or "dag/v1.1 cooked calculation",
            "observations": {
                **(evidence.meal.observations if evidence.meal.source else {}),
                "deep_fried": deep_fried,
            },
        }
    )
    return (
        facts,
        dict(
            per_serving=per_serving, per_100g=per_100g, cooked_mass_g=final_mass, servings=servings
        ),
        trace,
        missing,
    )
