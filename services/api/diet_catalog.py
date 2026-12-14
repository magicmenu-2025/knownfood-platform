"""Load one consistent revision of diet policy from canonical_core."""

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from packages.core.models import (
    DietAuthorityProfile,
    DietConflictResolution,
    DietDrugInteraction,
    DietIngredientRule,
    DietNutrientBound,
    DietProcessRule,
    DietProtocol,
)
from packages.core.models.base import JSONDict


def protocols(db: Session, slugs: list[str] | None = None) -> list[JSONDict]:
    query = select(DietProtocol).order_by(DietProtocol.kdp_code)
    if slugs is not None:
        query = query.where(DietProtocol.slug.in_(slugs))
    rows = list(db.scalars(query))
    by_id = {}
    profiles = {p.profile_id: p for p in db.scalars(select(DietAuthorityProfile))}
    for p in rows:
        by_id[p.protocol_id] = {
            "slug": p.slug,
            "code": p.kdp_code,
            "display_name": p.display_name,
            "tier": p.precedence_tier,
            "category": p.category,
            "authority": profiles[p.default_authority_profile_id].code,
            "pedigree": p.evidence_pedigree,
            "authority_pedigree": profiles[p.default_authority_profile_id].pedigree_tier,
            "modifier": p.is_modifier,
            "rd": p.requires_rd_supervision,
            "icd10": p.icd10_codes,
            "billing": p.hcpcs_cpt_codes,
            "snomed": p.fhir_snomed_code,
            "alerts": p.nutrient_gap_alerts_jsonb,
            "contraindications": p.contraindications_jsonb,
            **p.metadata_jsonb,
            "evidence_artifact_id": str(p.evidence_artifact_id),
            "bounds": [],
            "ingredient_rules": [],
            "process_rules": [],
            "drug_interactions": [],
        }
    if not rows:
        return []
    for b in db.scalars(
        select(DietNutrientBound)
        .where(DietNutrientBound.protocol_id.in_(by_id))
        .order_by(DietNutrientBound.bound_id)
    ):
        values = {
            "key": b.nutrient_key,
            "scope": b.scope,
            "unit": b.unit,
            "profile": profiles[b.authority_profile_id].code,
            "labs": b.is_individualized_by_labs,
            "id": str(b.bound_id),
            "evidence_artifact_id": str(b.evidence_artifact_id),
            **json.loads(b.notes or "{}"),
        }
        for k, v in (
            ("min", b.min_val),
            ("max", b.max_val),
            ("target", b.target_val),
            ("hard_floor", b.hard_floor),
            ("hard_ceiling", b.hard_ceiling),
        ):
            values[k] = None if v is None else float(v)
        by_id[b.protocol_id]["bounds"].append(values)
    for i in db.scalars(
        select(DietIngredientRule)
        .where(DietIngredientRule.protocol_id.in_(by_id))
        .order_by(DietIngredientRule.rule_id)
    ):
        by_id[i.protocol_id]["ingredient_rules"].append(
            dict(
                target=i.target_identifier,
                action=i.action,
                id=str(i.rule_id),
                fail_closed_on_unknown=i.fail_closed_on_unknown,
                severity=i.severity,
                threshold=i.threshold_jsonb,
                profile=profiles[i.authority_profile_id].code if i.authority_profile_id else None,
            )
        )
    for rule in db.scalars(
        select(DietProcessRule)
        .where(DietProcessRule.protocol_id.in_(by_id))
        .order_by(DietProcessRule.process_rule_id)
    ):
        by_id[rule.protocol_id]["process_rules"].append(
            dict(
                **rule.parameters_jsonb,
                mode=rule.kitchen_mode,
                type=rule.rule_type,
                ref=rule.uo_or_kps_ref,
                id=str(rule.process_rule_id),
            )
        )
    for drug in db.scalars(
        select(DietDrugInteraction)
        .where(DietDrugInteraction.protocol_id.in_(by_id))
        .order_by(DietDrugInteraction.interaction_id)
    ):
        by_id[drug.protocol_id]["drug_interactions"].append(
            dict(
                drug=drug.drug_class_or_name,
                mechanism=drug.interaction_mechanism,
                severity=drug.clinical_severity,
                **drug.rule_payload_jsonb,
            )
        )
    return list(by_id.values())


def conflicts(db: Session, slugs: list[str]) -> list[dict[str, Any]]:
    return [
        dict(
            code=c.conflict_code,
            kind=c.conflict_type,
            a=c.protocol_a_slug,
            b=c.protocol_b_slug,
            winner=c.winning_protocol_slug,
            override=c.resolved_bounds_override_jsonb,
            mitigation=c.culinary_mitigation_jsonb,
            rd=c.requires_rd_escalation,
        )
        for c in db.scalars(
            select(DietConflictResolution)
            .where(
                DietConflictResolution.protocol_a_slug.in_(slugs),
                DietConflictResolution.protocol_b_slug.in_(slugs),
            )
            .order_by(DietConflictResolution.conflict_code)
        )
    ]
