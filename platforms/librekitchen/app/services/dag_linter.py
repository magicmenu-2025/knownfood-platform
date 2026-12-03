import asyncio
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from decimal import Decimal
from math import isfinite
from typing import Any

import httpx

from app.clients.knownfood import ConceptClient
from app.services.dag_models import (
    Consumption,
    DagInputError,
    Graph,
    Ingredient,
    LintIssue,
    LintReport,
    Process,
    SubRecipe,
    Substitute,
    Window,
)
from openfood_schemas.product import AllergenState, AllergenStates, IngredientConcept

MAX_SUBRECIPE_DEPTH = 5
MAX_VISITED_NODES = 10_000
ALLERGENS = tuple(AllergenStates.model_fields)
ALLERGEN_RANK = {
    AllergenState.free_from: 0,
    AllergenState.unknown: 1,
    AllergenState.may_contain: 2,
    AllergenState.contains: 3,
}
HYDRATION_CONCEPTS = {"water", "stock", "ice", "broth", "ice-cubes"}
HYDRATION_SUFFIXES = ("-water", "-stock", "-ice", "-broth")


@dataclass(frozen=True)
class RecipeReference:
    graph: Graph
    base_servings: float


RecipeLookup = Callable[[SubRecipe], Awaitable[RecipeReference | None]]


@dataclass
class LintResult:
    report: LintReport
    allergens: dict[str, str]
    nutrition: dict[str, float]
    mass_g: Decimal | None


def topology(graph: Graph, report: LintReport) -> tuple[list[str], dict[str, list[str]], set[str]]:
    node_ids = {node.node_id for node in graph.nodes}
    if len(node_ids) != len(graph.nodes):
        report.errors.append(LintIssue(code="DUPLICATE_NODE_ID", message="Node IDs must be unique"))
    ingredients = {node.node_id for node in graph.nodes if isinstance(node, Ingredient)}
    dependents: dict[str, set[str]] = defaultdict(set)
    inputs: dict[str, list[str]] = defaultdict(list)
    alternatives = set()
    seen = set()
    for edge in graph.edges:
        origin, target = edge.from_node_id, edge.to_node_id
        key = (origin, target, edge.type)
        if key in seen:
            report.errors.append(LintIssue(code="DUPLICATE_EDGE", message=f"Duplicate edge {key}"))
            continue
        seen.add(key)
        if origin not in node_ids or target not in node_ids:
            report.errors.append(LintIssue(code="UNKNOWN_NODE", message=f"Unknown endpoint {key}"))
            continue
        if isinstance(edge, Substitute):
            if origin == target or origin not in ingredients or target not in ingredients:
                report.errors.append(
                    LintIssue(
                        code="INVALID_SUBSTITUTE",
                        message="A substitution must connect two different ingredient nodes",
                    )
                )
            alternatives.add(origin)
            continue
        if isinstance(edge, Window) and edge.min_delay_seconds > edge.max_delay_seconds:
            report.errors.append(
                LintIssue(code="INVALID_WINDOW", message=f"Minimum exceeds maximum for {key}")
            )
        dependents[origin].add(target)
        if edge.carries_mass and origin not in inputs[target]:
            inputs[target].append(origin)

    degrees = dict.fromkeys(node_ids, 0)
    for neighbors in dependents.values():
        for neighbor in neighbors:
            degrees[neighbor] += 1
    ready = deque(sorted(node for node in degrees if not degrees[node]))
    order = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for neighbor in sorted(dependents[node]):
            degrees[neighbor] -= 1
            if not degrees[neighbor]:
                ready.append(neighbor)
    if len(order) != len(node_ids):
        report.errors.append(
            LintIssue(code="CYCLE_DETECTED", message="PRECEDES and WINDOW edges form a cycle")
        )
    return order, inputs, alternatives


def ingredient_mass(node: Ingredient, concept: IngredientConcept | None) -> Decimal | None:
    quantity = Decimal(str(node.quantity))
    if node.si_unit == "g":
        return quantity
    if node.si_unit == "ml" and concept is not None and concept.density_g_per_ml is not None:
        return quantity * Decimal(str(concept.density_g_per_ml.root))
    if node.si_unit == "each" and node.mass_g_per_each is not None:
        return quantity * Decimal(str(node.mass_g_per_each))
    return None


def allergen_rollup(items: list[dict[str, Any]]) -> dict[str, str]:
    return {
        allergen: max(
            (entry.get(allergen) or AllergenState.unknown for entry in items),
            key=ALLERGEN_RANK.__getitem__,
            default=AllergenState.unknown,
        )
        for allergen in ALLERGENS
    }


def nutrition_rollup(
    items: list[tuple[dict[str, Any], Decimal]], servings: float, report: LintReport
) -> dict[str, float]:
    if not items:
        return {}
    common_nutrients = set.intersection(*(set(values) for values, _ in items))
    nutrition = {}
    for name in sorted(common_nutrients):
        total = sum(Decimal(str(values[name])) * scale for values, scale in items)
        amount = float(total / Decimal(str(servings)))
        if not isfinite(amount):
            report.errors.append(
                LintIssue(code="NUTRITION_OUT_OF_RANGE", message=f"Computed {name} is too large")
            )
            continue
        nutrition[name] = amount
    return nutrition


def material_balance(
    graph: Graph,
    order: list[str],
    inputs: dict[str, list[str]],
    known_mass: dict[str, Decimal | None],
    report: LintReport,
) -> Decimal | None:
    nodes = {node.node_id: node for node in graph.nodes}
    outgoing_count: dict[str, int] = defaultdict(int)
    for origins in inputs.values():
        for origin in origins:
            outgoing_count[origin] += 1

    mass = dict(known_mass)
    for node_id in order:
        node = nodes[node_id]
        if isinstance(node, (Ingredient, SubRecipe)):
            continue
        origins = inputs.get(node_id, [])
        incoming = [mass.get(origin) for origin in origins]
        total = None
        if incoming and all(value is not None for value in incoming):
            total = sum(
                (
                    value / outgoing_count[origin]
                    for origin, value in zip(origins, incoming, strict=True)
                    if value is not None
                ),
                start=Decimal(0),
            )
        mass[node_id] = total
        if not isinstance(node, Process):
            continue
        multiplier = Decimal(str(node.yield_factor if node.yield_factor is not None else 1))
        output = Decimal(str(node.output_mass_g)) if node.output_mass_g is not None else None
        if not Decimal("0.05") <= multiplier <= 2:
            report.errors.append(
                LintIssue(
                    code="INVALID_YIELD_FACTOR",
                    message="Yield factor must be within 0.05 and 2.0",
                    node_id=node_id,
                )
            )
        has_hydration = any(
            isinstance(ingredient := nodes[origin], Ingredient)
            and (
                (slug := ingredient.concept_uri.removeprefix("kf:concept:")) in HYDRATION_CONCEPTS
                or slug.endswith(HYDRATION_SUFFIXES)
            )
            for origin in origins
        )
        limit = Decimal("1.15")
        if (
            multiplier > limit
            or (output is not None and total is not None and output > total * limit)
        ) and not has_hydration:
            report.errors.append(
                LintIssue(
                    code="UNEXPLAINED_MASS_GAIN",
                    message="Output mass gains more than 15% without an incoming hydration edge",
                    node_id=node_id,
                )
            )
        if total is None and (output is not None or node.yield_factor is not None):
            report.warnings.append(
                LintIssue(
                    code="MASS_BALANCE_INCOMPLETE",
                    message="Incoming mass could not be computed",
                    node_id=node_id,
                )
            )
        mass[node_id] = (
            output if output is not None else (total * multiplier if total is not None else None)
        )

    sinks = [node_id for node_id in order if node_id not in outgoing_count]
    served = [mass[node_id] for node_id in sinks if isinstance(nodes[node_id], Consumption)]
    if not served:
        served = [mass[node_id] for node_id in sinks if isinstance(nodes[node_id], Process)]
    if not served or any(value is None for value in served):
        return None
    return sum((value for value in served if value is not None), start=Decimal(0))


class KnownFoodUnavailable(RuntimeError):
    pass


class DagLinter:
    def __init__(self, client: ConceptClient, lookup: RecipeLookup) -> None:
        self.client = client
        self.lookup = lookup
        self.concepts: dict[str, IngredientConcept | None] = {}
        self.references: dict[tuple[str, str, str], RecipeReference | None] = {}
        self.visited_nodes = 0

    async def lint(self, graph: Graph, base_servings: float, recipe_uri: str) -> LintResult:
        report = LintReport()
        result = await self._walk(graph, base_servings, (recipe_uri,), report)
        return result

    async def _load_concepts(self, graph: Graph) -> None:
        needed = sorted(
            {
                node.concept_uri
                for node in graph.nodes
                if isinstance(node, Ingredient) and node.concept_uri not in self.concepts
            }
        )
        for index in range(0, len(needed), 12):
            batch = needed[index : index + 12]
            results = await asyncio.gather(
                *(self.client.get_ingredient_concept(uri) for uri in batch), return_exceptions=True
            )
            for uri, result in zip(batch, results, strict=True):
                if isinstance(result, (httpx.HTTPError, ValueError)):
                    raise KnownFoodUnavailable("KnownFood concept lookup failed") from result
                if isinstance(result, BaseException):
                    raise result
                self.concepts[uri] = result

    async def _walk(
        self, graph: Graph, base_servings: float, ancestry: tuple[str, ...], report: LintReport
    ) -> LintResult:
        self.visited_nodes += len(graph.nodes)
        if self.visited_nodes > MAX_VISITED_NODES:
            raise DagInputError("SUBRECIPE_GRAPH_LIMIT", "Expanded recipe exceeds the node limit")
        order, inputs, alternatives = topology(graph, report)
        if report.errors:
            return LintResult(report, {}, {}, None)
        await self._load_concepts(graph)
        allergens: list[dict[str, Any]] = []
        nutrients: list[tuple[dict[str, Any], Decimal]] = []
        mass: dict[str, Decimal | None] = {}
        production_inputs = {origin for origins in inputs.values() for origin in origins}
        for node in graph.nodes:
            if isinstance(node, Ingredient):
                concept = self.concepts[node.concept_uri]
                weight = ingredient_mass(node, concept)
                mass[node.node_id] = weight
                if concept is None:
                    report.all_concepts_resolved = False
                    report.warnings.append(
                        LintIssue(
                            code="UNRESOLVED_CONCEPT",
                            message=node.concept_uri,
                            node_id=node.node_id,
                        )
                    )
                allergens.append(
                    concept.intrinsic_allergens.model_dump(exclude_none=True) if concept else {}
                )
                if node.node_id in alternatives and node.node_id not in production_inputs:
                    continue
                if weight is None:
                    report.warnings.append(
                        LintIssue(
                            code="UNKNOWN_INGREDIENT_MASS",
                            message="Nutrition requires density for ml or mass per each",
                            node_id=node.node_id,
                        )
                    )
                if concept is None or weight is None:
                    nutrients.append(({}, Decimal(0)))
                else:
                    nutrients.append(
                        (
                            concept.nutrition_per_100g.model_dump(exclude_none=True),
                            weight / 100,
                        )
                    )
            elif isinstance(node, SubRecipe):
                child = await self._subrecipe(node, ancestry, report)
                if child is not None:
                    quantity = Decimal(str(node.servings))
                    allergens.append(child.allergens)
                    nutrients.append((child.nutrition, quantity))
                    mass[node.node_id] = child.mass_g
        return LintResult(
            report,
            allergen_rollup(allergens),
            nutrition_rollup(nutrients, base_servings, report),
            material_balance(graph, order, inputs, mass, report),
        )

    async def _subrecipe(
        self, node: SubRecipe, ancestry: tuple[str, ...], report: LintReport
    ) -> LintResult | None:
        if node.recipe_uri in ancestry:
            report.errors.append(
                LintIssue(code="SUBRECIPE_CYCLE", message=node.recipe_uri, node_id=node.node_id)
            )
            return None
        if len(ancestry) > MAX_SUBRECIPE_DEPTH:
            report.errors.append(
                LintIssue(
                    code="SUBRECIPE_DEPTH_EXCEEDED", message=node.recipe_uri, node_id=node.node_id
                )
            )
            return None
        key = (node.recipe_uri, node.recipe_version, node.recipe_content_hash_sha256)
        if key not in self.references:
            self.references[key] = await self.lookup(node)
        ref = self.references[key]
        if ref is None:
            report.errors.append(
                LintIssue(
                    code="SUBRECIPE_NOT_FOUND",
                    message="Recipe URI, version and hash must identify an intact revision",
                    node_id=node.node_id,
                )
            )
            return None

        result = await self._walk(
            ref.graph, ref.base_servings, (*ancestry, node.recipe_uri), report
        )
        if result.mass_g is not None:
            result.mass_g *= Decimal(str(node.servings)) / Decimal(str(ref.base_servings))
        return result
