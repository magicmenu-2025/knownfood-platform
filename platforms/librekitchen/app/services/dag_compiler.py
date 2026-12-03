"""Evaluate selected ingredient paths, including scaled, hash-pinned subrecipes."""

from collections import defaultdict
from collections.abc import Iterator
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import ConceptClient, IngredientProfile
from app.db.models import DagRevision, Json, RecipeDag
from app.services.constraint_merger import CompiledConstraintEnvelope
from app.services.dag_linter import (
    KnownFoodUnavailable,
    allergen_rollup,
    ingredient_mass,
    nutrition_rollup,
)
from app.services.dag_models import Ingredient, LintReport
from app.services.dag_service import expand_graph
from openfood_schemas.product import IngredientConcept


@dataclass
class Choice:
    node: Json
    edge: Json


Slot = tuple[str, str]
Selection = dict[Slot, Choice]


def sections(graph: Json, path: str = "") -> Iterator[tuple[str, Json]]:
    yield path, graph
    for node in graph["nodes"]:
        if node["type"] == "SUB_RECIPE":
            yield from sections(node["expanded_graph"], path + node["node_id"] + "/")


def options(graph: Json) -> tuple[dict[Slot, Json], dict[Slot, list[Choice]]]:
    active = {}
    choices: dict[Slot, list[Choice]] = defaultdict(list)
    for path, part in sections(graph):
        nodes = {n["node_id"]: n for n in part["nodes"] if n["type"] == "INGREDIENT"}
        alternatives = set()
        for edge in part["edges"]:
            if edge["type"] == "SUBSTITUTE":
                alt, target = edge["from_node_id"], edge["to_node_id"]
                alternatives.add(alt)
                choices[path, target].append(Choice(nodes[alt], edge))
        for name, node in nodes.items():
            if name not in alternatives:
                active[path, name] = node
    return active, choices


def selected_node(original: Json, choice: Choice | None) -> Json:
    if choice is None:
        return original
    return {
        **choice.node,
        "node_id": original["node_id"],
        "quantity": original["quantity"] * choice.edge["quantity_multiplier"],
    }


@dataclass
class Assessment:
    violations: list[str]
    review: list[str]
    nutrients: Json
    allergens: Json
    checks: Json
    sourcing: list[Json]

    def score(self, selection: Selection) -> tuple[int, int, int, int, float]:
        return (
            len(self.violations),
            len(self.review),
            len(selection),
            -sum(c.edge.get("rd_verified", False) for c in selection.values()),
            -sum(c.edge.get("culinary_fidelity_score", 0) for c in selection.values()),
        )


@dataclass
class Catalog:
    concepts: dict[str, IngredientConcept | None]
    profiles: dict[str, IngredientProfile | None]

    @classmethod
    async def load(cls, graph: Json, client: ConceptClient) -> "Catalog":
        catalog = cls({}, {})
        for _, part in sections(graph):
            for node in part["nodes"]:
                uri = node.get("concept_uri")
                if not uri or uri in catalog.concepts:
                    continue
                try:
                    catalog.concepts[uri] = await client.get_ingredient_concept(uri)
                    catalog.profiles[uri] = await client.get_ingredient_profile(uri)
                except (httpx.HTTPError, ValueError) as exc:
                    raise KnownFoodUnavailable("KnownFood compiler lookup failed") from exc
        return catalog


def assess(
    active: dict[Slot, Json],
    selection: Selection,
    catalog: Catalog,
    rules: CompiledConstraintEnvelope,
    servings: float,
) -> Assessment:
    facts = rules.model_dump(mode="json", exclude_none=True)
    bans = set(facts["banned_additives"])
    free_from = sorted(a.allergen.value for a in rules.allergies)
    result = Assessment([], list(rules.review_reasons), {}, {}, {}, [])
    plants = set()
    nutrients = []
    allergens = []
    requirements: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
    for slot, original in active.items():
        node = selected_node(original, selection.get(slot))
        uri = node["concept_uri"]
        concept, profile = catalog.concepts[uri], catalog.profiles[uri]
        requirements[uri, node["si_unit"]] += Decimal(str(node["quantity"]))
        if node["si_unit"] != original["si_unit"]:
            result.violations.append(f"substitution_unit:{uri}")
        if concept is None:
            result.review.append(f"missing_concept:{uri}")
        states = concept.intrinsic_allergens.model_dump(exclude_none=True) if concept else {}
        allergens.append(states)
        for allergy in rules.allergies:
            state = states.get(allergy.allergen, "UNKNOWN")
            if state == "CONTAINS" or (allergy.cross_contact_zero and state != "FREE_FROM"):
                result.violations.append(f"allergen:{uri}:{allergy.allergen}:{state}")
        if bans:
            if profile is None or profile.additives is None:
                result.review.append(f"missing_additives:{uri}")
            elif banned := bans.intersection(profile.additives):
                result.violations.extend(f"additive:{uri}:{code}" for code in sorted(banned))
        if rules.max_upf_score is not None:
            if profile is None or profile.upf_score is None:
                result.review.append(f"missing_upf:{uri}")
            elif profile.upf_score > rules.max_upf_score:
                result.violations.append(f"upf:{uri}")
        if rules.dietary_laws:
            if profile is None or profile.cultural_laws is None:
                result.review.append(f"missing_cultural_laws:{uri}")
            elif set(rules.dietary_laws).difference(profile.cultural_laws):
                result.violations.append(f"cultural_laws:{uri}")
        if concept and concept.botanical_plant_species_id:
            plants.add(concept.botanical_plant_species_id)
        mass = ingredient_mass(Ingredient.model_validate(node), concept)
        values = concept.nutrition_per_100g.model_dump(exclude_none=True) if concept else {}
        if profile and profile.omega3_mg_per_100g is not None:
            values["omega3_mg"] = profile.omega3_mg_per_100g
        if profile and profile.glycemic_load_per_100g is not None:
            values["glycemic_load"] = profile.glycemic_load_per_100g
        nutrients.append((values if mass is not None else {}, (mass or Decimal(0)) / 100))
    report = LintReport()
    result.nutrients = nutrition_rollup(nutrients, servings, report)
    result.review.extend(issue.code for issue in report.errors)
    result.allergens = allergen_rollup(allergens)
    for key, limits in facts["per_meal_nutrient_envelope"].items():
        value = result.nutrients.get(key)
        passed = value is not None and limits.get("minimum", 0) <= value <= limits.get(
            "maximum", float("inf")
        )
        result.checks[key] = {**limits, "actual": value, "passed": passed}
        if not passed:
            (result.review if value is None else result.violations).append(f"nutrient:{key}")
    for key, limit in rules.daily_nutrient_envelope.items():
        value = result.nutrients.get(key)
        if limit.maximum is not None and value is not None and value > limit.maximum:
            result.violations.append(f"daily_maximum:{key}")
        # A single recipe cannot establish adherence over a day.
        result.review.append(f"daily_plan_required:{key}")
    if rules.max_glycemic_load_per_meal is not None:
        load = result.nutrients.get("glycemic_load")
        if load is None:
            result.review.append("missing_glycemic_load")
        elif load > rules.max_glycemic_load_per_meal:
            result.violations.append("glycemic_load")
    if rules.min_unique_plants_per_meal and len(plants) < rules.min_unique_plants_per_meal:
        result.violations.append("plant_diversity")
    if rules.min_unique_plants_per_week and len(plants) < rules.min_unique_plants_per_week:
        result.review.append("weekly_plant_history_required")
    for (uri, unit), quantity in sorted(requirements.items()):
        result.sourcing.append(
            {
                "concept_uri": uri,
                "quantity_si": float(quantity),
                "unit_si": unit,
                "required_free_from_allergens": free_from,
                "banned_additives": sorted(bans),
            }
        )
    return result


def materialize(graph: Json, active: dict[Slot, Json], selection: Selection) -> Json:
    adapted = deepcopy(graph)
    for path, part in sections(adapted):
        part["edges"] = [e for e in part["edges"] if e["type"] != "SUBSTITUTE"]
        nodes = []
        for node in part["nodes"]:
            slot = path, node["node_id"]
            if node["type"] == "INGREDIENT":
                if slot not in active:
                    continue
                node = selected_node(node, selection.get(slot))
            nodes.append(node)
        part["nodes"] = nodes
        ids = {n["node_id"] for n in nodes}
        part["edges"] = [e for e in part["edges"] if {e["from_node_id"], e["to_node_id"]} <= ids]
    return adapted


def kitchen_constraints(
    graph: Json, rules: CompiledConstraintEnvelope, catalog: Catalog, result: Assessment
) -> list[Json]:
    modifications = []
    texture = rules.iddsi.model_dump(mode="json", exclude_none=True) if rules.iddsi else {}
    level = texture.get("food_level")
    for path, part in sections(graph):
        nodes = {n["node_id"]: n for n in part["nodes"]}
        inputs: dict[str, list[Json]] = defaultdict(list)
        for edge in part["edges"]:
            if edge.get("carries_mass", True):
                inputs[edge["to_node_id"]].append(nodes[edge["from_node_id"]])
        served = [n for n in nodes.values() if n["type"] == "CONSUMPTION"]
        reachable: set[str] = set()
        pending = served.copy()
        while pending:
            name = pending.pop()["node_id"]
            if name not in reachable:
                reachable.add(name)
                pending.extend(inputs[name])
        if not served or any(
            n["node_id"] not in reachable
            for n in nodes.values()
            if n["type"] in {"INGREDIENT", "SUB_RECIPE"}
        ):
            result.review.append(f"incomplete_serving_path:{path}")
        for name, node in nodes.items():
            if node["type"] == "CONSUMPTION" and not path and rules.reheat_equipment:
                capability = node.get("reheat_equipment") or node.get("hardware_capability")
                capability = {
                    "microwave_only": "MICROWAVE",
                    "DRY_HEAT": "OVEN",
                    "INDUCTION": "STOVETOP",
                }.get(capability, capability)
                if (node["service_mode"] == "CHILL_AND_REHEAT" or capability) and (
                    capability not in rules.reheat_equipment
                ):
                    result.violations.append(f"reheat_equipment:{name}")
            if node["type"] != "PROCESS" or level not in (5, 6):
                continue
            for ingredient in inputs[name]:
                if ingredient["type"] != "INGREDIENT":
                    continue
                profile = catalog.profiles.get(ingredient["concept_uri"])
                if not profile or profile.form is None:
                    result.review.append(f"unknown_food_form:{ingredient['concept_uri']}")
                elif profile.form != "liquid":
                    criteria = node.setdefault("exit_criteria", {})
                    existing = criteria.get("max_particle_size_mm", 15)
                    if type(existing) not in (float, int) or existing <= 0:
                        result.review.append(f"invalid_particle_size:{name}")
                        break
                    size = min(existing, 15 if level == 6 else 4)
                    criteria["max_particle_size_mm"] = size
                    modifications.append({"node_id": path + name, "max_particle_size_mm": size})
                    break
        if not path:
            for node in nodes.values():
                if node["type"] != "CONSUMPTION":
                    continue
                incoming = inputs[node["node_id"]]
                if level in (3, "regular_easy_to_chew") or "drink_level" in texture:
                    criteria = node.get("exit_criteria", {}).get("iddsi", {})
                    if not isinstance(criteria, dict) or any(
                        criteria.get(axis) != target
                        for axis, target in texture.items()
                        if axis == "drink_level" or target in (3, "regular_easy_to_chew")
                    ):
                        result.review.append("texture_verification_required")
                if level == 4 and (
                    not incoming
                    or any(
                        (n.get("hardware_capability"), n.get("operation")) != ("BLEND", "BLEND")
                        for n in incoming
                    )
                ):
                    result.violations.append("puree_blend_required")
                if level in (5, 6) and (
                    not incoming
                    or any(n["type"] not in {"PROCESS", "SUB_RECIPE"} for n in incoming)
                ):
                    result.review.append("texture_process_required")
    return modifications


class DagCompiler:
    def __init__(self, db: AsyncSession, client: ConceptClient) -> None:
        self.db = db
        self.client = client

    async def evaluate_and_adapt(
        self,
        dag_revision: DagRevision,
        compiled_envelope: CompiledConstraintEnvelope,
        servings: float = 1,
    ) -> Json:
        rules = compiled_envelope
        response: Json = {
            "status": "NEEDS_RD_REVIEW",
            "conflicts": [c.model_dump() for c in rules.conflicts],
            "adapted_dag_json": None,
            "applied_substitutions": [],
            "iddsi_modifications": [],
            "nutrient_check_table": {},
            "sourcing_requirements": [],
        }
        if rules.conflicts:
            return response
        dag = await self.db.get_one(RecipeDag, dag_revision.dag_id)
        graph = await expand_graph(self.db, dag, dag_revision, servings)
        catalog = await Catalog.load(graph, self.client)
        active, choices = options(graph)

        def evaluate(selection: Selection) -> tuple[Assessment, Json, list[Json]]:
            result = assess(active, selection, catalog, rules, servings)
            adapted = materialize(graph, active, selection)
            modifications = kitchen_constraints(adapted, rules, catalog, result)
            return result, adapted, modifications

        selection: Selection = {}
        result, adapted, modifications = evaluate(selection)
        if result.violations or result.review:
            beam = [(result.score(selection), selection)]
            for slot, alternatives in choices.items():
                if slot not in active:
                    continue
                candidates = list(beam)
                for _, current in beam:
                    for choice in alternatives:
                        candidate = {**current, slot: choice}
                        evaluation, _, _ = evaluate(candidate)
                        candidates.append((evaluation.score(candidate), candidate))
                beam = sorted(candidates, key=lambda item: item[0])[:16]
            selection = beam[0][1]
            result, adapted, modifications = evaluate(selection)

        status = "ADAPTED_COMPLIANT" if selection or modifications else "COMPLIANT"
        if result.violations:
            status = "INCOMPATIBLE"
        elif result.review:
            status = "NEEDS_RD_REVIEW"
        return {
            **response,
            "status": status,
            "adapted_dag_json": adapted,
            "applied_substitutions": [
                {
                    "node_id": path + name,
                    "from_concept_uri": active[path, name]["concept_uri"],
                    "to_concept_uri": choice.node["concept_uri"],
                    **choice.edge,
                }
                for (path, name), choice in selection.items()
            ],
            "iddsi_modifications": modifications,
            "nutrient_check_table": result.checks,
            "sourcing_requirements": result.sourcing,
            "nutrition_per_serving": result.nutrients,
            "allergens": result.allergens,
            "violations": result.violations,
            "review_reasons": result.review,
        }
