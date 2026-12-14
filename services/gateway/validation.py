"""Apply the existing recipe topology, mass-balance and allergen lint to inline plans."""

import json
from decimal import Decimal
from pathlib import Path

from app.services.dag_linter import allergen_rollup, material_balance, topology
from app.services.dag_models import Consumption, Graph, Ingredient, LintReport, Process, SubRecipe
from pydantic import ValidationError

from services.physics.gate import Dag, Json

FOUNDATION = json.loads((Path(__file__).parents[1] / "physics/ingredients.json").read_bytes())
FOODS = FOUNDATION["foods"]


async def lint_plan(dag: Dag) -> Json:
    # Strip only v1.1 extensions before running the deployed v1 contract.
    graph_data = {
        "nodes": [
            n.model_dump(
                exclude_unset=True, exclude={"physics_state", "params", "uo_id", "process_spec_ref"}
            )
            for n in dag.nodes
        ],
        "edges": [e.model_dump(exclude_unset=True) for e in dag.edges],
    }
    try:
        graph = Graph.model_validate(graph_data)
    except (ValidationError, ValueError) as exc:
        return {"errors": [str(exc)[:1200]], "warnings": [], "all_concepts_resolved": False}
    report = LintReport()
    order, inputs, _ = topology(graph, report)
    result = report.model_dump()
    if report.errors:
        return result
    masses = {}
    categories = {}
    allergens = []
    unresolved = []
    if not any(isinstance(n, Consumption) for n in graph.nodes):
        unresolved.append("A consumption node is required")
    for node in graph.nodes:
        if isinstance(node, Ingredient):
            if node.si_unit == "g":
                masses[node.node_id] = Decimal(str(node.quantity))
            else:
                unresolved.append(node.node_id + ": gram mass required")
            fdc_id = node.concept_uri.removeprefix("kf:concept:fdc-")
            source = FOODS.get(fdc_id)
            if not source:
                unresolved.append(f"Unresolved ingredient {node.concept_uri}")
            else:
                categories[node.node_id] = source["category"]
            # The USDA nutrient file provides no verified free-from assessments.
            allergens.append({})
        if isinstance(node, SubRecipe):
            unresolved.append("Sub-recipe requires expanded, hash-checked upstream lint")
    total = material_balance(graph, order, inputs, masses, report)
    if total is None or total <= 0:
        unresolved.append("Unknown or empty served mass")
    nodes = {n.node_id: n for n in dag.nodes}
    hazards = {}
    for key in order:
        hazard = set().union(*(hazards.get(parent, set()) for parent in inputs.get(key, [])))
        if categories.get(key) in {
            "Poultry Products",
            "Beef Products",
            "Pork Products",
            "Lamb, Veal, and Game Products",
            "Finfish and Shellfish Products",
            "Sausages and Luncheon Meats",
        }:
            hazard.add(key)
        # Conservative default for a planned endpoint. Alternative lethality requires site evidence.
        if (
            nodes[key].type == "PROCESS"
            and nodes[key].uo_id in {f"UO-{i:02}" for i in range(7, 19)}
            and (nodes[key].params.min_core_temp_f or 0) >= 165
            and nodes[key].params.completion_gate
        ):
            hazard.clear()
        hazards[key] = hazard
        if nodes[key].type == "CONSUMPTION" and hazard:
            unresolved.append(f"{key}: unresolved cold-point gate for " + ", ".join(sorted(hazard)))
        if isinstance(next(n for n in graph.nodes if n.node_id == key), Process) and not inputs.get(
            key
        ):
            unresolved.append(f"{key}: process has no material inputs")
    result = report.model_dump()
    result["warnings"] += unresolved
    result.update(
        all_concepts_resolved=not unresolved,
        served_mass_g=float(total) if total else None,
        allergens=allergen_rollup(allergens),
    )
    return result
