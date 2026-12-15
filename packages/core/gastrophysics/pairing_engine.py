from itertools import combinations, permutations
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import Field, PrivateAttr, model_validator

from .colorimetry import Lab, Measurement, de00
from .geometry import Tier
from .registry import RULES
from .rheology import Mode

Unit = Annotated[float, Field(ge=0, le=1)]
Pct = Annotated[float, Field(ge=0, le=100)]
PH = Annotated[float, Field(ge=0, le=14)]


class Sensory(Measurement):
    acidity_ph: PH = 7
    lipid_load_pct: Pct = 0
    protein_density_g_per_100g: Pct = 0
    tannin_astringency: Unit = 0
    sweetness_brix: Pct = 0
    salinity_pct: Pct = 0
    umami_index: Unit = 0
    chemesthesis_shu: float = Field(default=0, ge=0, le=16_000_000)
    aromatic_weight: Unit = 0


class Physical(Measurement):
    cie_lab: Lab
    texture_tier: Literal["T1", "T2", "T3", "T4", "T5"]
    morphology: str = Field(min_length=1, max_length=80)
    aw: Unit
    temp_c: float = Field(ge=-30, le=200)
    yield_stress_pa: float = Field(default=0, ge=0, le=5000)
    particle_mm: float | None = Field(default=None, ge=0, le=100)
    marine_pufa: bool = False
    iron_mg_per_l: float | None = Field(default=None, ge=0, le=1000)
    traits: set[
        Literal[
            "delicate",
            "allium",
            "sulfur",
            "chlorophyll",
            "unstabilized_dairy",
            "wet_pigment",
            "pale",
            "cold_fragile",
            "bitter",
            "bold_sauce",
            "foam",
            "rigid_gel",
            "syneresis",
            "solid_garnish",
        ]
    ] = Field(default_factory=set)
    aroma_family: str = "neutral"
    functional_roles: set[str] = Field(default_factory=set)


class Component(Measurement):
    formulation_id: UUID | None = None
    _verified_exclusions: set[str] = PrivateAttr(default_factory=set)
    component_id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=180)
    slot: Annotated[int, Field(ge=1, le=5)]
    upstream_uo_nodes: list[Annotated[str, Field(pattern=r"^UO-(?:0[1-9]|1[0-9]|2[0-4])$")]] = (
        Field(default_factory=list, max_length=24)
    )
    sensory_vector: Sensory
    physical_profile: Physical
    mass_g: float = Field(gt=0, le=5000)
    compounds: set[str] = Field(default_factory=set, max_length=100)
    sodium_mg: float | None = Field(default=None, ge=0, le=50000)


class Diet(Measurement):
    allergens_excluded: set[str] = Field(default_factory=set)
    max_sodium_mg_per_svg: float | None = Field(default=None, ge=0, le=10000)
    iddsi_level: Literal[4, 5] | None = None


class Pairing(Measurement):
    mode: Mode
    service_tier: Tier = "home"
    cuisine_grammar: Literal["western", "east_asian", "indian"] = "western"
    dietary_constraints: Diet = Field(default_factory=Diet)
    components: list[Component] = Field(min_length=2, max_length=12)
    # Enumerate actual physical contacts. Omission conservatively assumes contact.
    contacts: list[tuple[str, str]] | None = Field(default=None, max_length=66)

    @model_validator(mode="after")
    def identifiers(self) -> "Pairing":
        ids = {c.component_id for c in self.components}
        if len(ids) != len(self.components) or sum(c.slot == 1 for c in self.components) != 1:
            raise ValueError("Each component needs a unique ID and the plate needs one anchor")
        if self.contacts and any(a == b or not {a, b} <= ids for a, b in self.contacts):
            raise ValueError("Contacts must join distinct components on this plate")
        if self.dietary_constraints.iddsi_level and self.mode != "clinical_iddsi":
            raise ValueError("IDDSI constraints require clinical mode")
        return self


def audit_pairing(plate: Pairing) -> dict[str, Any]:
    food = plate.components
    anchor = next(c for c in food if c.slot == 1)
    violations: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}

    def flag(n: int, *items: Component) -> None:
        rule = RULES[f"AP-{n:02}"]
        ids = tuple(sorted(c.component_id for c in items))
        violations[rule["id"], ids] = {
            k: rule[k]
            for k in ("id", "severity", "mechanism", "recovery", "ref_ids", "related_myth_ids")
        } | {"component_ids": ids}

    contacts = None if plate.contacts is None else {frozenset(pair) for pair in plate.contacts}
    for a, b in permutations(food, 2):
        x, y = a.physical_profile, b.physical_profile
        v, w = a.sensory_vector, b.sensory_vector
        if x.marine_pufa and y.iron_mg_per_l is not None and y.iron_mg_per_l >= 1.5:
            flag(1, a, b)
        if a.slot == 1 and v.lipid_load_pct <= 12 and w.tannin_astringency >= 0.7:
            flag(2, a, b)
        if "delicate" in x.traits and (
            {"allium", "sulfur"} & y.traits or w.chemesthesis_shu > 1000
        ):
            flag(3, a, b)
        if contacts is not None and frozenset((a.component_id, b.component_id)) not in contacts:
            continue
        if "chlorophyll" in x.traits and x.temp_c >= 50 and w.acidity_ph < 4.5:
            flag(4, a, b)
        if "unstabilized_dairy" in x.traits and x.temp_c >= 50 and w.acidity_ph <= 4.6:
            flag(5, a, b)
        if "wet_pigment" in x.traits and ("pale" in y.traits or w.acidity_ph >= 7):
            flag(6, a, b)
        if x.aw < 0.60 and y.aw > 0.93:
            flag(7, a, b)
        if "cold_fragile" in x.traits and y.temp_c > 60:
            flag(8, a, b)
        if "bold_sauce" in x.traits & y.traits and x.aroma_family != y.aroma_family:
            flag(12, a, b)
    colors = [c.physical_profile.cie_lab for c in food]
    if all(de00(a, b) < 15 and abs(a[0] - b[0]) < 15 for a, b in combinations(colors, 2)):
        flag(9, *food)
    tiers = {c.physical_profile.texture_tier for c in food}
    if plate.mode != "clinical_iddsi" and len(food) >= 3 and tiers <= {"T3", "T4"}:
        flag(10, *food)
    heavy = [c for c in food if c.sensory_vector.lipid_load_pct > 20]
    resets = [
        c
        for c in food
        if c.sensory_vector.acidity_ph < 4.2 or "bitter" in c.physical_profile.traits
    ]
    if len(heavy) >= 2 and not resets:
        flag(11, *heavy)
    codes = {k[0] for k in violations}
    overlap = any(anchor.compounds & c.compounds for c in food if c is not anchor)
    grammar = overlap if plate.cuisine_grammar == "western" else not overlap
    garnish = all(
        bool(
            c.physical_profile.functional_roles
            & {"aroma", "acid", "crunch", "salinity", "bitterness"}
        )
        and bool(c.physical_profile.functional_roles & {"color", "geometry", "height", "gloss"})
        for c in food
        if c.slot == 5
    )
    vector = [
        grammar and not codes & {"AP-01", "AP-02", "AP-03", "AP-11"},
        (
            tiers <= {"T3", "T4"}
            if plate.mode == "clinical_iddsi"
            else len(tiers) >= 3 and bool(tiers & {"T1", "T2"})
        ),
        len({c.physical_profile.morphology for c in food}) >= 2,
        len(colors) >= 3 and all(de00(a, b) >= 15 for a, b in combinations(colors, 2)),
        not codes & {"AP-04", "AP-05", "AP-06", "AP-07", "AP-08"},
        bool(resets) and garnish,
    ]
    scores = dict(
        P1=6 * int(vector[0]) + 6 * int(vector[5]),
        P2=10 * int(vector[1]),
        P3=8 * int(vector[2]),
        P4=10 * int(vector[4]),
        P5=max(0, 10 - sum(8 if RULES[r]["severity"] == "critical" else 4 for r in codes)),
    )
    diet = plate.dietary_constraints
    holds = []
    if any(diet.allergens_excluded - c._verified_exclusions for c in food):
        holds.append("Verified formulation assessments required for each excluded allergen")
    if diet.max_sodium_mg_per_svg is not None and (
        any(c.sodium_mg is None for c in food)
        or sum(c.sodium_mg or 0 for c in food) > diet.max_sodium_mg_per_svg
    ):
        holds.append("Sodium limit exceeded or measurement missing")
    from .plating_engine import block, hazards

    hazards_found = hazards(
        plate,
        {},
        plate.dietary_constraints.iddsi_level or getattr(plate, "iddsi_level", None),
        False,
    )
    return (block(hazards_found) if hazards_found else {}) | dict(
        plate_pairing_score=0 if hazards_found else sum(scores.values()),
        pairing_sub_scores=scores,
        six_law_balance_vector={f"LAW-{i:02}": v for i, v in enumerate(vector, 1)},
        anti_pairing_violations=list(violations.values()),
        dietary_holds=holds,
        accent_gate_pass=garnish,
        provenance=dict(
            ref_ids=sorted({ref for r in RULES.values() for ref in r["ref_ids"]}),
            related_myth_ids=["MYTH-P03", "MYTH-P08", "MYTH-P09"],
        ),
    )


class Extensions(Measurement):
    beverage_pairing: bool = False
    include_zero_proof: bool = False
    multi_course_context: str | None = Field(default=None, max_length=80)


class Compose(Measurement):
    mode: Mode
    primary_anchor: Component
    service_tier: Tier = "home"
    cuisine_grammar: Literal["western", "east_asian", "indian"] = "western"
    dietary_constraints: Diet = Field(default_factory=Diet)
    include_extensions: Extensions = Field(default_factory=Extensions)
    candidates: list[Component] = Field(default_factory=list, max_length=32)


def beverage(food: list[Component], zero: bool) -> dict[str, Any]:
    mass = sum(c.mass_g for c in food)
    composite = {
        k: sum(getattr(c.sensory_vector, k) * c.mass_g for c in food) / mass
        for k in Sensory.model_fields
    }
    # Use the strongest acid and heat and the sweetest bite as pairing constraints.
    # A mass-weighted pH cannot describe the pH of an unmeasured buffered mixture.
    composite["acidity_ph"] = min(c.sensory_vector.acidity_ph for c in food)
    spicy = any(c.sensory_vector.chemesthesis_shu > 0 for c in food)
    marine = any(c.physical_profile.marine_pufa for c in food)
    styles = [
        ("Dry sparkling white", 3.0, 1.0, 12.0, False, None),
        ("Low-iron red", 3.5, 1.0, 13.0, True, 1.0),
        ("Sweet white", 3.0, 18.0, 8.0, False, None),
    ]
    if zero:
        styles.extend(
            [
                ("Sparkling verjus shrub", 2.9, 12.0, 0.0, False, 0.0),
                ("Unsweetened tea", 5.0, 0.0, 0.0, True, 0.0),
            ]
        )
    assessed = []
    for name, ph, brix, abv, tannic, iron in styles:
        failed = []
        if ph > composite["acidity_ph"]:
            failed.append("BEV-01")
        if tannic and composite["lipid_load_pct"] <= 12:
            failed.append("BEV-02")
        if brix < max(c.sensory_vector.sweetness_brix for c in food):
            failed.append("BEV-03")
        if spicy and abv >= 3:
            failed.append("BEV-04")
        if (marine and (iron is None or iron >= 1.5)) or (
            tannic and composite["umami_index"] >= 0.8
        ):
            failed.append("BEV-05")
        if abv == 0 and tannic and spicy:
            failed.append("BEV-06")
        assessed.append(
            dict(
                style=name,
                zero_proof=abv == 0,
                failed=failed,
                matched=not failed,
                evaluated_laws=["BEV-01", "BEV-02", "BEV-03", "BEV-04", "BEV-05"]
                + (["BEV-06"] if abv == 0 else []),
                mechanism="Ethanol can potentiate TRPV1 near 34°C" if "BEV-04" in failed else None,
            )
        )
    return dict(
        plate_sensory_vector=composite,
        styles=assessed,
        ref_ids=["REF-P33", "REF-P34"],
        replication_caveat="Illustrative beverage profiles. Confirm iron and composition for the actual bottle.",
    )


def compose(req: Compose) -> dict[str, Any]:
    from itertools import product

    from .presets import sides

    anchor = req.primary_anchor
    if anchor.slot != 1:
        raise ValueError("Primary anchor must occupy slot 1")
    pool = req.candidates or sides(req.mode)
    slots = [[c for c in pool if c.slot == n] for n in range(2, 6)]
    if not all(slots) or any(len(x) > 5 for x in slots):
        raise ValueError("Supply one to five candidates per side slot")
    best: dict[str, Any] = {}
    chosen: list[Component] = []
    best_rank: tuple[bool, bool, int] | None = None
    for option in product(*slots):
        meal = [anchor, *option]
        report = audit_pairing(
            Pairing(
                components=meal,
                mode=req.mode,
                service_tier=req.service_tier,
                cuisine_grammar=req.cuisine_grammar,
                dietary_constraints=req.dietary_constraints,
            )
        )
        rank = (
            report.get("status") != "CLINICAL_HARD_BLOCK",
            not bool(report["dietary_holds"]),
            report["plate_pairing_score"],
        )
        if best_rank is None or rank > best_rank:
            best_rank = rank
            best, chosen = report, meal
    holds = best["dietary_holds"] or best.get("status") == "CLINICAL_HARD_BLOCK"
    return best | dict(
        recommended_plate_slots=[] if holds else [c.model_dump(mode="json") for c in chosen[1:]],
        extensions=dict(
            beverage_pairing=beverage(chosen, req.include_extensions.include_zero_proof)
            if req.include_extensions.beverage_pairing
            and not holds
            and req.mode != "clinical_iddsi"
            else None,
            multi_course_context=dict(
                course=req.include_extensions.multi_course_context,
                aromatic_weight=round(
                    sum(c.mass_g * c.sensory_vector.aromatic_weight for c in chosen)
                    / sum(c.mass_g for c in chosen),
                    3,
                ),
                next_course="acidic or bitter reset"
                if any(c.sensory_vector.lipid_load_pct > 20 for c in chosen)
                else "increase body gradually",
                ref_ids=["REF-P32", "REF-P33"],
            )
            if req.include_extensions.multi_course_context
            else None,
        ),
    )
