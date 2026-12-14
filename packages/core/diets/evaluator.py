"""Evaluate measured serving facts against a resolved stack. Silence never clears a rule."""

from collections.abc import Mapping
from typing import Literal

from pydantic import Field

from packages.core.diets.additive_origin_classifier import classify_additives, normalized
from packages.core.diets.glp1_scorer import DV, ScoreInput, score_glp1
from packages.core.enums import AllergenCode, AllergenState, VerificationTier
from packages.core.models.base import JSONDict
from packages.core.schemas.catalog import AllergenAssessmentDTO
from packages.core.schemas.profiles import Amount, Contract, Positive, Text

KAS = dict(
    enumerate(
        (
            "peanuts",
            "tree_nuts",
            "milk",
            "eggs",
            "wheat",
            "soybeans",
            "fish",
            "crustacean_shellfish",
            "sesame",
            "gluten",
            "sulfites",
            "mustard",
            "celery",
            "lupin",
            "molluscs",
        ),
        1,
    )
)
FODMAP_CLASSES = {"fructans", "gos", "lactose", "excess_fructose", "sorbitol", "mannitol"}


class MealFacts(Contract):
    ingredient_statement_raw: str | None = None
    ingredient_names: list[str] = Field(default_factory=list)
    nutrients: dict[str, Amount | None] = Field(default_factory=dict)
    daily_totals: dict[str, Amount | None] = Field(default_factory=dict)
    period: str | None = None
    assessments: list[AllergenAssessmentDTO] = Field(default_factory=list)
    # Explicit observations must identify their evidence and basis in the trace.
    source: Text | None = None
    observations: dict[str, bool | None] = Field(default_factory=dict)
    fodmap_servings: list[dict[str, Amount | None]] = Field(default_factory=list)
    fodmap_limits_g: dict[str, Positive] = Field(default_factory=dict)
    texture_tests: dict[str, float | bool | None] = Field(default_factory=dict)
    processing: Literal[
        "INSUFFICIENT_DATA",
        "MINIMALLY_PROCESSED",
        "PROCESSED_CULINARY",
        "PROCESSED",
        "ULTRA_PROCESSED",
    ] = "INSUFFICIENT_DATA"


def allergen_name(code: str) -> str:
    if code in {a.value for a in AllergenCode}:
        return code
    if code.startswith("KAS-") and code[4:].isdigit() and int(code[4:]) in KAS:
        return KAS[int(code[4:])]
    raise ValueError(f"Unknown allergen identifier: {code}")


def fodmap_load(servings: list[dict[str, float | None]], limits: dict[str, float]) -> float | None:
    if not servings or set(limits) != FODMAP_CLASSES or any(v <= 0 for v in limits.values()):
        return None
    total = 0.0
    for row in servings:
        for k in sorted(limits):
            value = row.get(k)
            if value is None:
                return None
            total += value / limits[k]
    return total


def weighted_phosphorus(values: Mapping[str, float | None]) -> float | None:
    plant, animal, added = (
        values.get(k + "_phosphorus_mg") for k in ("plant", "animal", "inorganic")
    )
    return (
        None
        if plant is None or animal is None or added is None
        else 0.30 * plant + 0.50 * animal + 0.95 * added
    )


def evaluate_product(facts: MealFacts, stack: JSONDict) -> JSONDict:
    flags = classify_additives(facts.ingredient_statement_raw, facts.ingredient_names)
    matches = flags.model_dump()
    trace = list(stack["clinical_governance"]["calculation_trace"])
    trace.append(f"Serving evidence: {facts.source or 'ad-hoc submission'}")
    reasons: list[JSONDict] = []

    def reason(status: str, rule: str, detail: str) -> None:
        reasons.append(dict(status=status, rule=rule, detail=detail))

    nutrients = dict(facts.nutrients)
    phosphorus = weighted_phosphorus(nutrients)
    if phosphorus is not None:
        nutrients["bioavailable_phosphorus_mg"] = phosphorus
        trace.append(
            f"0.30*{nutrients['plant_phosphorus_mg']} + 0.50*{nutrients['animal_phosphorus_mg']} + 0.95*{nutrients['inorganic_phosphorus_mg']} = {phosphorus} mg bioavailable phosphorus"
        )
    energy = nutrients.get("energy_kcal")
    for key, source in (
        ("sat_fat_pct_kcal", "saturated_fat_g"),
        ("total_fat_pct_kcal", "total_fat_g"),
    ):
        value = nutrients.get(source)
        if energy and value is not None:
            nutrients[key] = 900 * value / energy
            trace.append(f"{key} = 900*{value}/{energy} = {nutrients[key]}")
    fat = nutrients.get("total_fat_g")
    protein = nutrients.get("protein_g")
    carbs = nutrients.get("total_carb_g")
    if fat is not None and protein is not None and carbs is not None and protein + carbs > 0:
        nutrients["ketogenic_ratio"] = fat / (protein + carbs)
        trace.append(f"Ketogenic ratio = {fat} / ({protein} + {carbs})")
    if energy:
        for field, percent in (
            ("total_carb_g", "carb_pct_kcal"),
            ("added_sugar_g", "added_sugar_pct_kcal"),
        ):
            value = nutrients.get(field)
            if value is not None:
                nutrients[percent] = value * 400 / energy
    for missing in stack["required_context"]:
        reason("UNKNOWN", missing, "Missing individualized context")
    for c in stack["conflicts"]:
        if c.get("unresolved") or c.get("blocked"):
            reason(
                "NON_COMPLIANT",
                str(c.get("target") or c.get("blocked") or c.get("nutrient_key")),
                "Unresolved hard conflict",
            )
    checks = set(stack["allergen_kas_codes"])
    if "celiac" in stack["protocol_slugs"]:
        checks.add("gluten")
    for code in sorted({allergen_name(c) for c in checks}):
        evidence = [a for a in facts.assessments if a.allergen_code.value == code]
        if len(evidence) != 1:
            reason("UNKNOWN", code, "A single current affirmative assessment is required")
            continue
        a = evidence[0]
        trace.append(
            f"{code}: {a.state.value}, {a.verification_tier.value}, evidence {a.evidence_id}"
        )
        if a.state in {
            AllergenState.CONTAINS,
            AllergenState.MAY_CONTAIN_SHARED_EQUIPMENT,
            AllergenState.MAY_CONTAIN_SHARED_FACILITY,
        }:
            reason("NON_COMPLIANT", code, a.state.value)
        elif a.state != AllergenState.VERIFIED_FREE_FROM or a.verification_tier not in {
            VerificationTier.RD_REVIEWED,
            VerificationTier.BRAND_ATTESTED,
        }:
            reason("UNKNOWN", code, a.state.value)
    label = normalized(" ".join([facts.ingredient_statement_raw or "", *facts.ingredient_names]))
    observations = dict(facts.observations) if facts.source else {}
    if any(r["target"] == "fodmap_stacking" for r in stack["constraints"]):
        load = fodmap_load(facts.fodmap_servings, facts.fodmap_limits_g)
        observations["fodmap_stacking"] = None if load is None or not facts.source else load <= 1
        trace.append(
            f"FODMAP load = sum({facts.fodmap_servings} / {facts.fodmap_limits_g}) = {load}"
        )
    for rule in stack["constraints"]:
        key = rule["target"]
        if key == "gluten":
            continue
        evidence_value = observations.get(key)
        if key in ("iddsi_test_liquidized", "iddsi_test_extremely_thick"):
            measures = facts.texture_tests if facts.source else {}
            tests = [
                measures.get("smooth"),
                measures.get("fork_drip_pass"),
                measures.get("spoon_tilt_pass"),
            ]
            if key == "iddsi_test_extremely_thick":
                tests.append(measures.get("zero_flow"))
            separation = measures.get("syneresis")
            evidence_value = (
                False
                if False in tests or separation is True
                else (True if all(v is True for v in tests) and separation is False else None)
            )
        elif key.startswith("iddsi_test_level_"):
            level = int(key.rsplit("_", 1)[-1])
            measures = facts.texture_tests if facts.source else {}
            if level == 4:
                tests = [
                    measures.get("spoon_tilt_pass"),
                    measures.get("smooth"),
                    measures.get("cohesive"),
                ]
                separation = measures.get("syneresis")
                evidence_value = (
                    False
                    if False in tests or separation is True
                    else (True if all(v is True for v in tests) and separation is False else None)
                )
            elif level in (0, 1, 2, 3):
                ml = measures.get("residual_ml")
                if (
                    type(ml) in (int, float)
                    and measures.get("syringe_valid") is True
                    and measures.get("seconds") == 10
                ):
                    assert ml is not None
                    evidence_value = (0 <= ml < 1, 1 < ml < 4, 4 < ml < 8, 8 < ml < 10)[level]
                else:
                    evidence_value = None
            elif level in (5, 6):
                width, length = measures.get("width_mm"), measures.get("length_mm")
                evidence_value = None
                if (
                    width is not None
                    and length is not None
                    and measures.get("adult_portion") is True
                ):
                    physical_checks = [
                        type(width) in (float, int) and 0 < width <= (4 if level == 5 else 15),
                        type(length) in (float, int) and 0 < length <= 15,
                        measures.get("fork_pressure_pass"),
                        None
                        if measures.get("dual_consistency") is None
                        else not measures["dual_consistency"],
                    ]
                    evidence_value = (
                        False
                        if False in physical_checks
                        else None
                        if None in physical_checks
                        else True
                    )
            else:
                evidence_value = observations.get("easy_to_chew_test_pass")
            trace.append(f"IDDSI {level}: measured {measures}")
        elif key in {
            "prescribed_ketogenic_ratio",
            "prescribed_phenylalanine_ceiling",
            "prescribed_bcaa_ceilings",
        }:
            evidence_value = None if key in stack["required_context"] else True
        elif key == "calcium_oxalate_pairing":
            moderate = observations.get("moderate_or_high_oxalate")
            ca = nutrients.get("calcium_mg")
            evidence_value = (
                True if moderate is False else None if moderate is None or ca is None else ca >= 300
            )
        elif key == "vitamin_k_consistency":
            evidence_value = (
                True
                if facts.daily_totals.get("vitamin_k1_ug") is not None
                and not stack["required_context"]
                else None
            )
        elif key == "deli_meat_165f":
            deli = observations.get("contains_deli_meat")
            evidence_value = (
                True
                if deli is False
                else observations.get("deli_meat_reheated_165f")
                if deli
                else None
            )
        elif key == "meat_with_dairy":
            if observations.get("contains_meat") and observations.get("contains_dairy"):
                evidence_value = True
            elif any(t in label for t in ("chicken", "beef", "turkey")) and any(
                t in label for t in ("dairy creamer", "milk", "cream cheese")
            ):
                evidence_value = True
        elif key in matches and key.startswith("has_"):
            evidence_value = True if evidence_value is True else matches[key]
        elif key in (
            "grapefruit",
            "seville_orange",
            "pomelo",
            "tangelo",
            "raw_sprouts",
            "unpasteurized_dairy",
            "honey",
            "aspartame",
            "gelatin",
            "caffeine",
            "peppermint",
            "chocolate",
        ):
            if key.replace("_", " ") in label:
                evidence_value = True
        elif key == "added_sugar":
            sugar = nutrients.get("added_sugar_g")
            evidence_value = None if sugar is None else sugar > 0
        elif key == "age_dependent_food_safety":
            continue
        if evidence_value is None:
            reason("UNKNOWN", key, "Required observation missing")
        elif evidence_value != (rule["action"] == "REQUIRE"):
            reason("NON_COMPLIANT", key, f"{rule['action']} failed")
        trace.append(f"{rule['slug']} {rule['action']} {key}: {evidence_value}")
    for b in stack["bounds"]:
        key, scope = b["key"], b["scope"]
        if b["period"] and b["period"] != facts.period:
            if facts.period is None:
                reason("UNKNOWN", key, "Meal timing required: " + b["period"])
            continue
        if scope in {"PER_DAY", "DAILY_VARIANCE_PCT"} and key not in facts.daily_totals:
            reason("UNKNOWN", key, "Requires a full day of measured intake")
            continue
        val = (facts.daily_totals if scope in {"PER_DAY", "DAILY_VARIANCE_PCT"} else nutrients).get(
            key
        )
        if scope == "PER_100KCAL":
            val = None if val is None or not energy else 100 * val / energy
        if val is None:
            reason("UNKNOWN", key, "Missing measurement on " + scope)
            continue
        if (b["min"] is not None and val < b["min"]) or (
            b["max"] is not None and (val > b["max"] or (b["exclusive"] and val == b["max"]))
        ):
            reason(
                "NON_COMPLIANT",
                key,
                f"{val} outside {b['min']} to {b['max']} {b['unit']} ({scope})",
            )
        if b["labs"]:
            reason("CONDITIONAL", key, "Requires individualized clinical review")
        trace.append(
            f"{key} {scope}: {val} vs [{b['min']}, {b['max']}], upper_exclusive={b['exclusive']}"
        )
    score = None
    if any(s.startswith("glp1-") for s in stack["protocol_slugs"]):
        phase = next(
            (
                s.split("-")[2].upper()
                for s in stack["protocol_slugs"]
                if s.startswith("glp1-phase-")
            ),
            "B",
        )
        markers = [
            matches[k]
            for k in (
                "has_artificial_dye",
                "has_artificial_sweetener",
                "has_hfcs",
                "has_synthetic_preservative",
                "has_trans_fat",
            )
        ]
        inp = dict(
            kcal=energy,
            protein_g=nutrients.get("protein_g"),
            fat_g=nutrients.get("total_fat_g"),
            micronutrients={k: nutrients.get(k) for k in DV},
            phase=phase,
            processing=facts.processing,
            upf_marker_present=None if None in markers else any(markers),
            deep_fried=observations.get("deep_fried") is True,
            nausea_or_gerd=bool(
                {"glp1-mod-nausea", "glp1-mod-gerd"} & set(stack["protocol_slugs"])
            ),
        )
        inp.update(
            {
                k: nutrients.get(k)
                for k in (
                    "energy_density_kcal_per_g",
                    "moisture_pct",
                    "soluble_fiber_g",
                    "insoluble_fiber_g",
                    "total_fiber_g",
                    "leucine_g",
                )
            }
        )
        score = score_glp1(ScoreInput.model_validate(inp))
        trace.extend(score.calculation_trace)
        if score.composite_score is None:
            reason("UNKNOWN", "GLP1CompatibilityScore", "Missing score components")
        if observations.get("deep_fried"):
            reason("NON_COMPLIANT", "UO-10", "Deep-frying conflicts with the active GLP-1 protocol")
    status = next(
        (
            s
            for s in ("NON_COMPLIANT", "UNKNOWN", "CONDITIONAL")
            if any(r["status"] == s for r in reasons)
        ),
        "COMPLIANT",
    )
    return dict(
        compatibility_status=status,
        blocking_reasons=reasons,
        GLP1CompatibilityScore=score.composite_score if score else None,
        subscores=score.subscores if score else None,
        score_metadata=score.model_dump() if score else None,
        clinical_governance={**stack["clinical_governance"], "calculation_trace": trace},
    )
