"""Archive first-party policy bytes, then replay reference rows in the caller's transaction."""

import json
from importlib.resources import files
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from packages.core.diets.fhir_r4 import SNOMED
from packages.core.diets.registry import POLICY_SOURCE, all_bounds, citation, corpus, unit
from packages.core.enums import LicenseTier
from packages.core.kitchen import retention_engine, yield_calculator
from packages.core.models import (
    Base,
    DietAuthorityProfile,
    DietConflictResolution,
    DietDrugInteraction,
    DietIngredientRule,
    DietNutrientBound,
    DietProcessRule,
    DietProtocol,
)
from services.pipelines.connectors.source import archive
from services.pipelines.enrichment.normalize_silver import evidence_for


def identity(*parts: str) -> UUID:
    return uuid5(NAMESPACE_URL, "https://knowing.food/diet/v2/" + "/".join(parts))


def seed_diets(db: Session) -> None:
    data = corpus()
    payload = files("packages.core.diets").joinpath("seed_data/protocols.json").read_bytes()
    evidence = archive(
        payload, "knownfood_diet_policy", POLICY_SOURCE, LicenseTier.PUBLIC_FACTUAL_CLEAN
    )
    db.execute(sa.text("SELECT pg_advisory_xact_lock(846304)"))

    for table, filename, url in (
        ("usda_cooking_yields_r2", "usda-yields-r2.csv", yield_calculator.SOURCE),
        ("usda_retention_r6", "usda-retention-r6.csv", retention_engine.SOURCE),
    ):
        raw = archive(
            (yield_calculator.DATA / filename).read_bytes(),
            table,
            url,
            LicenseTier.PUBLIC_DOMAIN_US_GOV,
            extension="csv",
        )
        evidence_for(db, raw, {"release_table": table, "artifact": filename})
    authorities = {p["code"]: p for p in data["profiles"]}
    snomed = {slug: code for code, slug in SNOMED.items()}

    def source(rule_id: str) -> dict[str, Any]:
        evidence_id = evidence_for(db, evidence, {"edition": data["edition"], "rule_id": rule_id})
        return {"license_tier": "FIRST_PARTY_CANONICAL", "evidence_artifact_id": evidence_id}

    def put(model: type[Base], key: str, ident: UUID, **values: Any) -> None:
        stmt = insert(model).values({key: ident, **values})
        # Identical replay must preserve timestamps and any reviewed reference data.
        db.execute(stmt.on_conflict_do_nothing(index_elements=[key]))

    for p in data["profiles"]:
        put(
            DietAuthorityProfile,
            "profile_id",
            identity(p["code"]),
            **{k: v for k, v in p.items() if k != "url"},
            **source(p["code"]),
        )
    for rule in data["protocols"]:
        code, profile = rule["code"], identity(rule["authority"])
        origin = source(code)
        put(
            DietProtocol,
            "protocol_id",
            identity(code),
            kdp_code=code,
            slug=rule["slug"],
            display_name=rule["slug"].replace("-", " ").title(),
            category=rule["category"],
            precedence_tier=rule["tier"],
            evidence_pedigree="KF-U",
            default_authority_profile_id=profile,
            requires_rd_supervision=rule["tier"] <= 4,
            fhir_snomed_code=snomed.get(rule["slug"]),
            is_modifier=rule.get("modifier", False),
            icd10_codes=rule.get("icd10", []),
            hcpcs_cpt_codes=rule.get("billing", []),
            nutrient_gap_alerts_jsonb=rule.get("alerts", []),
            contraindications_jsonb=rule.get("contraindications", []),
            metadata_jsonb={
                "edition": data["edition"],
                "citation": citation(rule),
                "parameters": rule.get("parameters", {}),
                "authority": rule["authority"],
                "authority_reference": authorities[rule["authority"]],
                "mitigations": rule.get("mitigations", []),
                "refs": rule.get("refs", []),
            },
            **origin,
        )
        for i, bound in enumerate(all_bounds(rule)):
            put(
                DietNutrientBound,
                "bound_id",
                identity(code, "bound", str(i)),
                protocol_id=identity(code),
                authority_profile_id=identity(bound["profile"]),
                nutrient_key=bound["key"],
                scope=bound["scope"],
                unit=unit(bound["key"]) + ("/kg" if bound["scope"] == "PER_KG_RBW" else ""),
                min_val=bound["min"],
                max_val=bound["max"],
                target_val=bound.get("target"),
                is_individualized_by_labs=bound.get("labs", False),
                notes=json.dumps(
                    {k: bound[k] for k in ("period", "exclusive", "lens") if k in bound}
                ),
                **origin,
            )
        for action, targets in (("EXCLUDE", rule["exclude"]), ("REQUIRE", rule["require"])):
            for target in targets:
                process = target in {
                    "deep_fried",
                    "kosher_equipment_segregation",
                    "food_safety",
                    "deli_meat_165f",
                    "reheat_quality",
                    "cool_service",
                    "feeding_window",
                    "age_dependent_food_safety",
                } or target.startswith("iddsi_test_")
                if process:
                    kind = {
                        "deep_fried": "BLOCK_UO",
                        "kosher_equipment_segregation": "EQUIPMENT_SEGREGATION",
                        "cool_service": "TEMP_SERVING",
                        "feeding_window": "TEMPORAL_WINDOW",
                        "age_dependent_food_safety": "GEOMETRY_CHOKING",
                    }.get(target, "TEXTURE_IDDSI" if target.startswith("iddsi") else "HACCP_LOCK")
                    put(
                        DietProcessRule,
                        "process_rule_id",
                        identity(code, "process", target),
                        protocol_id=identity(code),
                        rule_type=kind,
                        uo_or_kps_ref=(
                            "UO-10"
                            if target == "deep_fried"
                            else next(iter(rule.get("refs", [])), None)
                        ),
                        parameters_jsonb={
                            "target": target,
                            "action": action,
                            **rule.get("parameters", {}),
                        },
                        **origin,
                    )
                else:
                    kind = (
                        "ADDITIVE_FLAG"
                        if target.startswith("has_")
                        else "ALLERGEN_KAS"
                        if target == "gluten"
                        else "FOOD_GROUP"
                    )
                    put(
                        DietIngredientRule,
                        "rule_id",
                        identity(code, action, target),
                        protocol_id=identity(code),
                        target_type=kind,
                        target_identifier=target,
                        action=action,
                        severity="CRITICAL" if rule["tier"] <= 2 else "MAJOR",
                        rationale=citation(rule),
                        **origin,
                    )
        if rule.get("drug"):
            put(
                DietDrugInteraction,
                "interaction_id",
                identity(code, "drug"),
                protocol_id=identity(code),
                drug_class_or_name=rule["drug"],
                interaction_mechanism=rule["mechanism"],
                rule_payload_jsonb={"exclude": rule["exclude"], "require": rule["require"]},
                clinical_severity="MAJOR",
                **origin,
            )
    for code, a, b, kind, winner, override, mitigation in data["conflicts"]:
        put(
            DietConflictResolution,
            "resolution_id",
            identity(code),
            conflict_code=code,
            protocol_a_slug=a,
            protocol_b_slug=b,
            conflict_type=kind,
            winning_protocol_slug=winner,
            resolved_bounds_override_jsonb=override,
            culinary_mitigation_jsonb={"instruction": mitigation},
            requires_rd_escalation=True,
            clinical_rationale="Knowing Food DIET/V2 §6.2, " + code,
            **source(code),
        )
