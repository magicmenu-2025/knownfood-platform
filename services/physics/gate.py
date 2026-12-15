"""Evaluate planned operations. A plan cannot attest that a kitchen batch passed."""

from collections import Counter, defaultdict
from graphlib import CycleError, TopologicalSorter
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from packages.core.gastrophysics.state import PlatingState
from services.physics.calculators import boiling_point, required_hold, simulate
from services.physics.models import Cookware, KitchenContext, Pan, Payload, Percent, Umami
from services.physics.operations import WINDOWS
from services.physics.registry import FOODS

Json = dict[str, Any]
Temperature = Annotated[float, Field(ge=-100, le=550)]
Nonnegative = Annotated[float, Field(ge=0, le=1000000)]
NodeId = Annotated[str, Field(min_length=1, max_length=100)]
Operation = Annotated[str, Field(pattern=r"^UO-(?:0[1-9]|[12][0-9]|30)$")]


class PhysicsState(Payload):
    mass_g: Nonnegative | None = None
    thickness_mm: Nonnegative | None = None
    core_temp_c: Temperature | None = None
    surface_temp_c: Temperature | None = None
    surface_aw: float | None = Field(None, ge=0, le=1)
    surface_free_water_g: Nonnegative | None = None
    ph: float | None = Field(None, ge=0, le=14)
    salinity_pct: Percent | None = None
    fat_pct: Percent | None = None
    emulsion_phase: str | None = Field(None, max_length=50)
    euc_mg_100g: Nonnegative | None = None
    collagen_hydrolysis_pct: Percent | None = None
    viscosity_regime: str | None = Field(None, max_length=50)


class Parameters(Payload):
    controls: dict[str, Annotated[float, Field(allow_inf_nan=False)]] = Field(
        default_factory=dict, max_length=30
    )
    cookware_id: Cookware | None = None
    pan_floor_occupancy_pct: Percent | None = None
    pan_surface_temp_c: Temperature | None = None
    estimated_surface_water_g: Nonnegative | None = None
    wet_unblotted: bool | None = None
    preheated: bool | None = None
    clock_only: bool | None = None
    wash_raw_poultry: bool | None = None
    duration_min: Nonnegative | None = None
    has_minced_garlic: bool | None = None
    temp_c: Temperature | None = None
    adds_acid_ph: float | None = Field(None, ge=0, le=14)
    firm_roots_or_legumes: bool | None = None
    tender: bool | None = None
    dairy_fat_pct: Percent | None = None
    base_ph: float | None = Field(None, ge=0, le=14)
    soft_herbs: bool | None = None
    salt_mushrooms_before_browning: bool | None = None
    rinsed_risotto: bool | None = None
    starch: Literal["corn", "potato", "tapioca", "arrowroot", "wheat", "waxy"] | None = None
    starch_pct: Percent | None = None
    freeze_thaw: bool | None = None
    salt_teaspoons: Nonnegative | None = None
    salt_kind: (
        Literal["diamond_crystal_kosher", "maldon_flake", "morton_kosher", "fine_table_salt"] | None
    ) = None
    volume_retained_ratio: float | None = Field(None, gt=0, le=1)
    pre_reduction_salinity_pct: Percent | None = None
    pre_shredded_cheese: bool | None = None
    emulsifier: bool | None = None
    free_oil: bool | None = None
    flavor_contrast: bool | None = None
    acid_finish: bool | None = None
    parallel_prep: bool | None = None
    sealed_crust: bool | None = None
    drenched_crust: bool | None = None
    danger_zone_min: Nonnegative | None = None
    ferment_ph: float | None = Field(None, ge=0, le=14)
    protein_class: Literal["chicken_5pct_fat", "beef_pork"] | None = None
    min_core_temp_f: float | None = Field(None, ge=32, le=250)
    target_final_temp_f: float | None = Field(None, ge=32, le=250)
    pull_temp_f: float | None = Field(None, ge=32, le=250)
    hold_seconds: Nonnegative | None = None
    glutamate_mg_100g: Nonnegative | None = None
    imp_mg_100g: Nonnegative | None = None
    gmp_mg_100g: Nonnegative | None = None
    completion_gate: str | None = Field(None, max_length=500)


class Node(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    node_id: NodeId
    type: Literal["INGREDIENT", "PROCESS", "CONSUMPTION", "SUB_RECIPE"]
    uo_id: Operation | None = None
    params: Parameters = Field(default_factory=Parameters)
    plating_state: PlatingState | None = None
    physics_state: PhysicsState = Field(default_factory=PhysicsState)
    quantity: Nonnegative | None = None
    si_unit: str | None = None
    output_mass_g: Nonnegative | None = None
    yield_factor: float | None = Field(None, gt=0, le=2)
    process_spec_ref: str | None = None


class Edge(BaseModel):
    model_config = ConfigDict(extra="allow")
    from_node_id: NodeId
    to_node_id: NodeId
    type: Literal["PRECEDES", "WINDOW", "SUBSTITUTE"]
    carries_mass: bool = True


class Dag(BaseModel):
    model_config = ConfigDict(extra="allow")
    dag_id: str | None = Field(None, max_length=250)
    nodes: list[Node] = Field(min_length=1, max_length=1000)
    edges: list[Edge] = Field(max_length=5000)

    @model_validator(mode="after")
    def connected_identifiers(self) -> "Dag":
        ids = {node.node_id for node in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError("Duplicate node IDs")
        types = {n.node_id: n.type for n in self.nodes}
        plated = {n.node_id for n in self.nodes if n.plating_state is not None}
        if any(types[n] not in {"PROCESS", "CONSUMPTION"} for n in plated):
            raise ValueError("Plating state requires a terminal process or consumption node")
        if any(
            e.from_node_id in plated and types.get(e.to_node_id) != "CONSUMPTION"
            for e in self.edges
        ):
            raise ValueError("A plating state can feed only terminal consumption")
        seen = set()
        for edge in self.edges:
            key = (edge.from_node_id, edge.to_node_id, edge.type)
            if key in seen or key[0] not in ids or key[1] not in ids or key[0] == key[1]:
                raise ValueError("Duplicate or invalid edge")
            seen.add(key)
        return self


# A check applies only to the operation that owns the measurement.
def inspect(node: Node, ctx: KitchenContext, firm: bool, incoming: PhysicsState) -> list[Json]:
    p, u = node.params, node.uo_id
    bp = boiling_point(ctx.elevation_ft)
    temp = p.temp_c
    violations = []

    def issue(rule: str, math: str, action: str, severity: str = "major") -> None:
        violations.append(
            dict(
                rule_id="PHY-" + rule,
                node_id=node.node_id,
                criticality=severity,
                spec_ref="kf:spec:ksp-0007#R-" + rule,
                physics_math=math,
                auto_repair_action=action,
            )
        )

    if u:
        window = WINDOWS[u]
        measured = p.controls.get(window.parameter)
        if measured is not None and not window.low <= measured <= window.high:
            issue(
                window.rule,
                f"{u}: {window.parameter}={measured:g}; allowed {window.low:g} to {window.high:g}.",
                f"Adjust {window.parameter} within the process window.",
                "safety" if window.rule == "W3" else "major",
            )
    if u in {"UO-07", "UO-08", "UO-11"}:
        pan = p.cookware_id or ctx.cookware_id
        load = p.pan_floor_occupancy_pct
        water = p.estimated_surface_water_g
        if load is not None and load > 60:
            issue(
                "T1",
                f"Food occupies {load:g}% of usable area (limit 60%).",
                "Split into spaced batches.",
            )
        if p.pan_surface_temp_c is not None and p.pan_surface_temp_c >= 20:
            budget = simulate(
                Pan(
                    calculator="pan_collapse",
                    cookware_id=pan,
                    elevation_ft=ctx.elevation_ft,
                    preheat_temp_c=min(350, p.pan_surface_temp_c),
                )
            )
            if water is not None and water > budget["max_surface_water_g"]:
                issue(
                    "T1",
                    f"{water:g} g surface water exceeds {budget['max_surface_water_g']} g heat reserve.",
                    "Blot the surface or split the batch.",
                )
        if p.wet_unblotted:
            issue(
                "T2",
                f"Free surface water boils near {bp:.1f} °C, below the 140 °C browning target.",
                "Blot and air-dry before browning.",
            )
        if (
            pan == "nonstick_ptfe_10in"
            and p.pan_surface_temp_c is not None
            and p.pan_surface_temp_c > 240
        ):
            issue(
                "T2",
                f"PTFE target {p.pan_surface_temp_c:g} °C exceeds 240 °C.",
                "Choose uncoated, heat-rated cookware.",
                "safety",
            )
    if p.preheated is False or p.clock_only:
        issue(
            "T3",
            "Time alone omits geometry (conduction time scales with thickness squared).",
            "Specify preheat and a sensory or probe endpoint.",
        )
    if (u == "UO-14" and temp is not None and temp >= bp - 1) or (
        u in {"UO-08", "UO-11", "UO-12"}
        and p.pull_temp_f is not None
        and p.target_final_temp_f is not None
        and p.pull_temp_f >= p.target_final_temp_f
    ):
        issue(
            "T4",
            f"Liquid {temp} °C, local boiling point {bp:.1f} °C; pull {p.pull_temp_f} °F, final {p.target_final_temp_f} °F.",
            "Control the simmer and verify the final core temperature.",
        )
    if p.has_minced_garlic and temp is not None and temp >= 150 and (p.duration_min or 0) > 2:
        issue(
            "C1",
            f"Garlic at {temp:g} °C for {p.duration_min} min exceeds the 2 min browning limit.",
            "Move garlic to a brief UO-21 bloom.",
        )
    if p.adds_acid_ph is not None and p.adds_acid_ph < 4.6 and firm:
        issue(
            "C2",
            f"Acid at pH {p.adds_acid_ph} enters before the tenderness gate.",
            "Delay acid until the vegetables are tender.",
        )
    ph = p.base_ph if p.base_ph is not None else incoming.ph
    if temp is not None and (
        (
            p.dairy_fat_pct is not None
            and p.dairy_fat_pct < 25
            and ph is not None
            and ph < 5
            and temp > 82
        )
        or (u == "UO-24" and temp >= bp - 3)
    ):
        issue(
            "C3",
            f"Emulsion exposed to {temp:g} °C at base pH {ph}.",
            "Temper dairy or mount butter off heat.",
        )
    if (
        p.soft_herbs and temp is not None and temp > 71 and (p.duration_min or 0) > 2
    ) or p.salt_mushrooms_before_browning:
        issue(
            "C4",
            f"Aromatic exposure {temp} °C for {p.duration_min} min; early mushroom salt {bool(p.salt_mushrooms_before_browning)}.",
            "Finish with herbs and season mushrooms after browning.",
        )
    if (
        p.rinsed_risotto
        or (p.starch == "corn" and p.freeze_thaw)
        or (p.starch in {"potato", "arrowroot", "tapioca"} and temp is not None and temp > 85)
        or (p.starch_pct is not None and not 1.5 <= p.starch_pct <= 3)
    ):
        issue(
            "R1",
            f"Starch {p.starch}, dose {p.starch_pct}%, temperature {temp} °C, freeze/thaw {p.freeze_thaw}, rinsed rice {p.rinsed_risotto}.",
            "Match the starch to its service regime and retain surface starch on risotto rice.",
        )
    salt = (
        p.pre_reduction_salinity_pct
        if p.pre_reduction_salinity_pct is not None
        else incoming.salinity_pct
    )
    ratio = p.volume_retained_ratio
    if (p.salt_teaspoons and p.salt_kind is None) or (
        ratio and salt is not None and salt / ratio > 1.35
    ):
        issue(
            "R2",
            f"{salt}% salt / {ratio} retained; volumetric dose {p.salt_teaspoons} tsp of {p.salt_kind}.",
            "Weigh salt and adjust after the final reduction.",
        )
    if (p.pre_shredded_cheese or p.free_oil) and p.emulsifier is not True:
        issue(
            "R3",
            "Free fat or coated shredded cheese lacks an emulsifier.",
            "Add a suitable binder and control shear.",
        )
    if p.flavor_contrast is False and p.acid_finish is False:
        issue(
            "R4",
            "No contrasting texture or finishing acidity is specified.",
            "Taste at service temperature and add the missing contrast.",
            "minor",
        )
    if p.parallel_prep is False:
        issue(
            "W1",
            "Independent prep activities are explicitly serialized.",
            "Run independent prep branches concurrently.",
            "minor",
        )
    if p.sealed_crust or p.drenched_crust:
        issue(
            "W2",
            "Trapped steam or sauce rehydrates the crisp surface.",
            "Vent on a rack and sauce at service.",
        )
    if (
        p.wash_raw_poultry
        or (p.danger_zone_min is not None and p.danger_zone_min > 240)
        or (u == "UO-30" and (p.ferment_ph is None or p.ferment_ph > 4.6))
    ):
        issue(
            "W3",
            f"Poultry wash {p.wash_raw_poultry}, time in danger zone {p.danger_zone_min} min, endpoint pH {p.ferment_ph}.",
            "Remove the wash and follow the governing validated time, temperature and pH process.",
            "safety",
        )
    if p.protein_class:
        dwell = (
            required_hold(p.protein_class, p.min_core_temp_f)
            if p.min_core_temp_f is not None
            else None
        )
        if dwell is None or p.hold_seconds is None or p.hold_seconds < dwell:
            issue(
                "W3",
                f"Minimum core {p.min_core_temp_f} °F for {p.hold_seconds} s; tabulated dwell {dwell} s.",
                "Specify a measured cold-point endpoint under the governing lethality specification.",
                "safety",
            )
    return violations


def merge_inputs(inputs: list[PhysicsState]) -> PhysicsState:
    if len(inputs) == 1:
        return inputs[0].model_copy()
    masses = [s.mass_g for s in inputs]
    if not inputs or any(w is None for w in masses):
        return PhysicsState()
    total = sum(w for w in masses if w is not None)
    state = PhysicsState(mass_g=total)
    for field in ("fat_pct", "salinity_pct"):
        if total and all(getattr(s, field) is not None for s in inputs):
            setattr(state, field, sum(getattr(s, field) * (s.mass_g or 0) for s in inputs) / total)
    return state


class CulinaryPhysicsGate:
    def audit(self, dag: Dag, ctx: KitchenContext, *, structural_lint: Json | None = None) -> Json:
        nodes = {n.node_id: n for n in dag.nodes}
        deps: dict[str, set[str]] = {n: set() for n in nodes}
        material: dict[str, list[str]] = defaultdict(list)
        outgoing: Counter[str] = Counter()
        for e in dag.edges:
            if e.type != "SUBSTITUTE":
                deps[e.to_node_id].add(e.from_node_id)
                if e.carries_mass and e.from_node_id not in material[e.to_node_id]:
                    material[e.to_node_id].append(e.from_node_id)
                    outgoing[e.from_node_id] += 1
        try:
            order = list(TopologicalSorter(deps).static_order())
        except CycleError as exc:
            raise ValueError("Recipe graph contains a cycle") from exc
        states: dict[str, PhysicsState] = {}
        firm: dict[str, bool] = {}
        violations: list[Json] = []
        incomplete = []
        carryover = []
        for key in order:
            n = nodes[key]
            parents = []
            for src in material[key]:
                part = states[src].model_copy()
                if part.mass_g is not None:
                    part.mass_g /= outgoing[src]
                parents.append(part)
            state = merge_inputs(parents)
            p = n.params
            firm[key] = (
                bool(p.firm_roots_or_legumes or any(firm[x] for x in material[key]))
                and not p.tender
            )
            violations.extend(inspect(n, ctx, firm[key], state))
            if n.type == "INGREDIENT" and n.si_unit == "g":
                state.mass_g = n.quantity
            ingredient = (
                FOODS.get(str(getattr(n, "concept_uri", "")).removeprefix("kf:concept:fdc-"))
                if n.type == "INGREDIENT"
                else None
            )
            if ingredient:
                state.fat_pct = ingredient.get("total_fat_g_100g")
            if n.yield_factor is not None and state.mass_g is not None:
                state.mass_g *= n.yield_factor
            if n.output_mass_g is not None:
                state.mass_g = n.output_mass_g
            if p.volume_retained_ratio and state.salinity_pct is not None:
                state.salinity_pct /= p.volume_retained_ratio
            if p.base_ph is not None:
                state.ph = p.base_ph
            if p.min_core_temp_f is not None:
                state.core_temp_c = (p.min_core_temp_f - 32) / 1.8
            if p.estimated_surface_water_g is not None:
                state.surface_free_water_g = p.estimated_surface_water_g
            if None not in (p.glutamate_mg_100g, p.imp_mg_100g, p.gmp_mg_100g):
                state.euc_mg_100g = simulate(
                    Umami(
                        calculator="yamaguchi_euc",
                        glu_mg_100g=p.glutamate_mg_100g or 0,
                        imp_mg_100g=p.imp_mg_100g or 0,
                        gmp_mg_100g=p.gmp_mg_100g or 0,
                    )
                )["euc_mg_100g"]
            updates = n.physics_state.model_dump(exclude_none=True)
            for field, original in state.model_dump(exclude_none=True).items():
                if field == "mass_g" and field in updates and updates[field] != original:
                    incomplete.append(f"{key}: declared mass conflicts with material balance")
                    updates.pop(field)
                elif (
                    field == "fat_pct"
                    and ingredient
                    and field in updates
                    and updates[field] != original
                ):
                    incomplete.append(
                        f"{key}: declared fat conflicts with the USDA ingredient record"
                    )
                    updates.pop(field)
            states[key] = PhysicsState.model_validate(state.model_dump() | updates)
            if n.type == "PROCESS":
                if n.uo_id and WINDOWS[n.uo_id].parameter not in p.controls:
                    incomplete.append(f"{key}: {WINDOWS[n.uo_id].parameter} required by {n.uo_id}")
                if not n.uo_id or not p.completion_gate or state.mass_g is None:
                    incomplete.append(f"{key}: operation, mass and completion gate required")
                if n.uo_id and n.process_spec_ref != f"kf:spec:kps-{3200 + int(n.uo_id[3:])}":
                    incomplete.append(f"{key}: operation specification binding required")
                if n.uo_id in {"UO-07", "UO-08", "UO-11"} and None in (
                    p.pan_floor_occupancy_pct,
                    p.pan_surface_temp_c,
                    p.wet_unblotted,
                    p.preheated,
                ):
                    incomplete.append(
                        f"{key}: browning load, preheat and surface condition required"
                    )
                if n.uo_id in {"UO-03", "UO-16", "UO-30"} or (
                    p.protein_class and (p.min_core_temp_f or 0) < 165
                ):
                    incomplete.append(
                        f"{key}: validated site procedure and operating conditions required"
                    )
                if p.pull_temp_f is not None:
                    change = (
                        (0, 0)
                        if n.uo_id == "UO-16"
                        else (3, 5)
                        if p.protein_class == "chicken_5pct_fat"
                        else (5, 15)
                    )
                    carryover.append(
                        dict(
                            node_id=key,
                            estimated_rise_f=change,
                            projected_f=[p.pull_temp_f + x for x in change],
                        )
                    )
        if not any(n.type == "PROCESS" for n in dag.nodes):
            incomplete.append("A process node is required")
        if (
            structural_lint is None
            or structural_lint.get("errors")
            or structural_lint.get("warnings")
            or structural_lint.get("all_concepts_resolved") is not True
        ):
            incomplete.append("Completed structural, mass and allergen lint required")
        passed = not incomplete and not any(v["criticality"] != "minor" for v in violations)
        return dict(
            dag_id=(dag.dag_id or getattr(dag, "recipe_uri", None) or "kf:dag:draft@0.1.0").replace(
                "lk:dag:", "kf:dag:", 1
            ),
            passed=passed,
            trust_tier_eligible="Tier 1P · Lint & Physics Verified" if passed else None,
            verification_scope="Recipe plan",
            node_states={k: s.model_dump() for k, s in states.items()},
            violations=violations,
            missing_evidence=incomplete,
            euc_mg_100g={
                k: states[k].euc_mg_100g for k, n in nodes.items() if n.type == "CONSUMPTION"
            },
            carryover_table=carryover,
            local_boiling_point_c=round(boiling_point(ctx.elevation_ft), 3),
        )
