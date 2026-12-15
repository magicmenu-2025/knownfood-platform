"""Intersect like nutrient bases and retain the provenance of every discarded interval."""

from collections import defaultdict
from decimal import Decimal

from packages.core.diets.registry import corpus, unit
from packages.core.models.base import JSONDict
from packages.core.schemas.diets import ClinicalGovernance, KitchenMode, PatientContextDTO


def scaled(value: float | None, factor: float) -> float | None:
    return None if value is None else float(Decimal(str(value)) * Decimal(str(factor)))


def interval(rows: list[JSONDict]) -> tuple[float | None, float | None, bool]:
    lo = max((r["min"] for r in rows if r.get("min") is not None), default=None)
    hi = min((r["max"] for r in rows if r.get("max") is not None), default=None)
    return lo, hi, any(r.get("exclusive") for r in rows if r.get("max") == hi and hi is not None)


def impossible(r: tuple[float | None, float | None, bool]) -> bool:
    lo, hi, exclusive = r
    return lo is not None and hi is not None and (lo > hi or (lo == hi and exclusive))


def resolve_stack(
    rules: list[JSONDict],
    templates: list[JSONDict],
    patient: PatientContextDTO,
    lens: str | None,
    mode: KitchenMode,
) -> JSONDict:
    if not rules:
        raise ValueError("Select at least one protocol")
    if lens is not None and lens not in {p["code"] for p in corpus()["profiles"]}:
        raise ValueError("Unknown authority profile")
    rules = sorted(rules, key=lambda r: (r["tier"], r["slug"]))
    slugs = [p["slug"] for p in rules]
    weight = patient.reference_body_weight_kg or 70.0
    assumed = False
    grouped: dict[tuple[str, str, str], list[JSONDict]] = defaultdict(list)
    trace: list[str] = []
    constraints: list[JSONDict] = []
    conflicts: list[JSONDict] = []
    overrides: list[JSONDict] = []
    mitigations = [m for r in rules for m in r.get("mitigations", [])]
    required_context: list[str] = []
    citations = [f"{p['citation']} · evidence {p['evidence_artifact_id']}" for p in rules]
    for p in rules:
        local = list(p["bounds"])
        if p["category"] == "GLP1" and patient.age_years is not None and patient.age_years >= 65:
            local.extend(
                dict(key=k, min=v, max=None, scope=s)
                for k, v, s in (
                    ("leucine_g", 3, "PER_MEAL"),
                    ("calcium_mg", 1200, "PER_DAY"),
                    ("vitamin_d_iu", 800, "PER_DAY"),
                )
            )
        if p["slug"].startswith("renal-eskd"):
            if patient.urine_output_ml is None:
                required_context.append("urine_output_ml")
            else:
                local.append(
                    dict(
                        key="fluid_ml",
                        min=None,
                        max=1000 + patient.urine_output_ml,
                        scope="PER_DAY",
                    )
                )
                trace.append(f"Dialysis fluid ceiling = 1000 + {patient.urine_output_ml} mL/day")
        if p["slug"] == "epilepsy-ketogenic":
            ratio = patient.prescribed_ketogenic_ratio
            if ratio is None:
                required_context.append("prescribed_ketogenic_ratio")
            else:
                local.append(dict(key="ketogenic_ratio", min=ratio, max=ratio, scope="PER_MEAL"))
        if p["slug"] == "pku":
            if patient.prescribed_phenylalanine_mg_day is None:
                required_context.append("prescribed_phenylalanine_ceiling")
            else:
                local.append(
                    dict(
                        key="phenylalanine_mg",
                        max=patient.prescribed_phenylalanine_mg_day,
                        min=None,
                        scope="PER_DAY",
                    )
                )
        if p["slug"] == "msud":
            for amino_acid in ("leucine_mg", "isoleucine_mg", "valine_mg"):
                if amino_acid not in patient.prescribed_bcaa_mg_day:
                    required_context.append("prescribed_bcaa_ceilings")
                else:
                    local.append(
                        dict(
                            key=amino_acid,
                            min=None,
                            max=patient.prescribed_bcaa_mg_day[amino_acid],
                            scope="PER_DAY",
                        )
                    )
        if p["slug"] == "drug-warfarin":
            if patient.daily_vit_k_target_ug is None:
                required_context.append("daily_vit_k_target_ug")
            else:
                variation = 0.15 if "glp1-phase-d-off-ramp" in slugs else 0.20
                target = patient.daily_vit_k_target_ug
                local.append(
                    dict(
                        key="vitamin_k1_ug",
                        min=scaled(target, 1 - variation),
                        max=scaled(target, 1 + variation),
                        scope="PER_DAY",
                    )
                )
                trace.append(f"Vitamin K1 = {target} ug/day × (1 ± {variation})")
        for b in local:
            if b.get("lens") and b["profile"] != (lens or p["authority"]):
                continue
            low = max(
                (n for n in (b.get("min"), b.get("hard_floor")) if n is not None), default=None
            )
            high = min(
                (n for n in (b.get("max"), b.get("hard_ceiling")) if n is not None), default=None
            )
            scope = b["scope"]
            if scope == "PER_KG_RBW":
                low, high = scaled(low, weight), scaled(high, weight)
                scope = "PER_DAY"
                assumed |= patient.reference_body_weight_kg is None
                trace.append(
                    f"{p['code']} {b['key']}: [{b['min']}, {b['max']}] × {weight} kg = [{low}, {high}]"
                )
            grouped[(b["key"], scope, b.get("period", ""))].append(
                dict(b, min=low, max=high, slug=p["slug"], tier=p["tier"])
            )
        for rule in [*p["ingredient_rules"], *p["process_rules"]]:
            if rule.get("mode", "both") in (mode, "both") and rule.get("profile") in (
                None,
                lens or p["authority"],
            ):
                constraints.append(dict(rule, slug=p["slug"], tier=p["tier"]))
        if p["slug"] == "infants-pediatrics":
            if patient.age_years is None:
                required_context.append("age_years")
            else:
                for limit, restriction in (
                    (1, "honey"),
                    (4, "choking_geometry"),
                    (2, "added_sugar"),
                ):
                    if patient.age_years < limit:
                        constraints.append(
                            dict(target=restriction, action="EXCLUDE", tier=1, slug=p["slug"])
                        )
        contraindicated = sorted(set(p.get("contraindications", [])) & set(slugs))
        if p["slug"] == "intermittent-fasting" and (
            patient.is_pregnant or (patient.age_years is not None and patient.age_years < 18)
        ):
            contraindicated.append("pregnancy_or_pediatric_context")
        if p["slug"] == "intermittent-fasting":
            contraindicated.extend(
                k
                for k in ("frail_elderly", "eating_disorder_history", "insulin_dependent")
                if getattr(patient, k) is True
            )
        if contraindicated:
            conflicts.append(
                dict(kind="HARD_INFEASIBILITY", blocked=p["slug"], with_protocols=contraindicated)
            )
    for c in templates:
        conflicts.append(
            dict(kind=c["kind"], code=c["code"], winner=c["winner"], protocols=[c["a"], c["b"]])
        )
        mitigations.append(c["mitigation"]["instruction"])
    result = []
    for (key, scope, period), group in sorted(grouped.items()):
        lo, hi, exclusive = original = interval(group)
        resolution = "FEASIBLE_NARROWING"
        unresolved = False
        active = group
        matching = [
            c
            for c in templates
            if c["override"].get("key") == key
            and c["override"].get("scope") == scope
            and "min_rbw" in c["override"]
        ]
        if matching:
            c = matching[0]
            if not (patient.is_dialysis and c["code"] == "GLP1_VS_CKD_PROTEIN"):
                o = c["override"]
                active = [r for r in group if r["slug"] not in (c["a"], c["b"])]
                overrides.extend(r for r in group if r not in active)
                active = active + [
                    dict(
                        min=scaled(o["min_rbw"], weight),
                        max=scaled(o["max_rbw"], weight),
                        tier=3,
                        slug=c["winner"],
                    )
                ]
                lo, hi, exclusive = interval(active)
                resolution = c["kind"]
        if impossible((lo, hi, exclusive)):
            resolution = "HARD_INFEASIBILITY"
            accepted: list[JSONDict] = []
            for tier in sorted({r["tier"] for r in active}):
                batch = [r for r in active if r["tier"] == tier]
                compatible = [r for r in batch if not impossible(interval(accepted + [r]))]
                overrides.extend(r for r in batch if r not in compatible)
                if impossible(interval(accepted + compatible)):
                    unresolved = True
                    break
                accepted.extend(compatible)
            if not unresolved:
                lo, hi, exclusive = interval(accepted)
        elif (
            not matching
            and len({r["slug"] for r in group}) > 1
            and lo is not None
            and hi is not None
            and hi - lo < 0.15 * (lo + hi) / 2
        ):
            resolution = "SOFT_TENSION"
        if resolution != "FEASIBLE_NARROWING":
            conflicts.append(
                dict(
                    kind=resolution,
                    nutrient_key=key,
                    original=list(original[:2]),
                    unresolved=unresolved,
                )
            )
        trace.append(
            f"{key}/{scope}/{period}: intersect {[(r['slug'], r['min'], r['max']) for r in group]} -> [{lo}, {hi}], upper_exclusive={exclusive}"
        )
        result.append(
            dict(
                key=key,
                scope=scope,
                period=period,
                unit=unit(key),
                min=lo,
                max=hi,
                exclusive=exclusive,
                classification=resolution,
                unresolved=unresolved,
                labs=any(r.get("labs") for r in group),
            )
        )
    for code in patient.allergen_kas_codes:
        trace.append(
            f"{code}: Tier 1 exclusion requires affirmative current verified-free-from evidence"
        )
    for target in sorted({r["target"] for r in constraints}):
        actions = {r["action"] for r in constraints if r["target"] == target}
        if {"REQUIRE", "EXCLUDE"} <= actions:
            competing = [r for r in constraints if r["target"] == target]
            tier = min(r["tier"] for r in competing)
            winning = [r for r in competing if r["tier"] == tier]
            unresolved = len({r["action"] for r in winning}) > 1
            conflicts.append(
                dict(
                    kind="HARD_INFEASIBILITY",
                    target=target,
                    unresolved=unresolved,
                    winner=None if unresolved else winning[0]["slug"],
                )
            )
            if not unresolved:
                losing = [r for r in competing if r["action"] != winning[0]["action"]]
                overrides.extend(losing)
                constraints = [r for r in constraints if r not in losing]
    rd = any(p["rd"] for p in rules) or bool(conflicts and any(p["tier"] <= 4 for p in rules))
    return dict(
        protocol_slugs=slugs,
        authority_profile_code=lens,
        kitchen_mode=mode,
        bounds=result,
        constraints=constraints,
        conflicts=conflicts,
        overridden_constraints=overrides,
        default_weight_assumed=assumed,
        required_context=sorted(set(required_context)),
        allergen_kas_codes=sorted(set(patient.allergen_kas_codes)),
        culinary_mitigations=mitigations,
        nutrient_gap_alerts=sorted({a for p in rules for a in p.get("alerts", [])}),
        contraindications=sorted({a for p in rules for a in p.get("contraindications", [])}),
        drug_interactions=[d for p in rules for d in p["drug_interactions"]],
        clinical_governance=ClinicalGovernance(
            requires_rd_supervision=rd, evidence_citations=citations, calculation_trace=trace
        ).model_dump(),
    )
