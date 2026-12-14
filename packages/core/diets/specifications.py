"""Machine-readable draft Stack 2 diet documents exported from canonical seed definitions."""

from hashlib import sha256
from importlib.resources import files

from packages.core.diets.glp1_scorer import DV, WEIGHTS
from packages.core.diets.registry import all_bounds, citation, corpus
from packages.core.models.base import JSONDict

SOURCE = "packages/core/diets/seed_data/protocols.json"
IDS = ("KSP-0008", "KHB-0004", "KDP-1002", "KDP-2021", "KDP-3004", "KDP-DRUG-001")


def specification(identifier: str) -> JSONDict:
    source = corpus()
    if identifier == "KSP-0008":
        title = "Dietary Protocol Constraint Algebra and Clinical Precedence"
        data = {
            "precedence": [
                "acute life-safety",
                "acute medical",
                "organ protection",
                "pharmacological adjunct",
                "religious",
                "lifestyle",
            ],
            "intersection": {
                "floor": "max(all minima and hard floors)",
                "ceiling": "min(all maxima and hard ceilings)",
            },
            "soft_tension": "feasible width < 0.15 * midpoint across competing protocols",
            "missing_measurement": "UNKNOWN",
            "default_reference_weight_kg": 70,
            "conflict_templates": source["conflicts"],
            "outcomes": ["FEASIBLE_NARROWING", "SOFT_TENSION", "HARD_INFEASIBILITY"],
        }
        summary = "Intersect constraints on matching units, meal periods and intake bases. Record conflicts and the evidence for each resolution."
    elif identifier == "KHB-0004":
        title = "Handbook, Volume IV — Clinical, Pharmacological and Dietary Reference Allowables"
        data = {
            "authority_ledger": source["profiles"],
            "divergence": source["divergence"],
            "protocols": source["protocols"],
            "glp1_score": {
                "weights": WEIGHTS,
                "daily_values": DV,
                "hydration_fiber": "KnownFood convention: 50 points for hydration plus 50 times soluble fiber fraction. Phase A halves HF above 8 g insoluble fiber. C/D adds 10 capped points for soluble fiber and density ≤1.25 kcal/g.",
            },
            "pedigree": {
                "KF-A": "Direct high-certainty recommendation or regulation",
                "KF-B": "Conditional guidance or observational evidence",
                "KF-S": "Reference standard or consensus benchmark",
                "KF-U": "Unreviewed institutional policy or insufficient evidence",
            },
            "grading": "GRADE or EAL grades require rule-specific assessment. Implementation policy does not inherit the grade of its background reference.",
        }
        summary = "Trace institutional thresholds, authority differences and product-score calculations to their editions."
    else:
        r = next((r for r in source["protocols"] if r["code"] == identifier), None)
        if r is None:
            raise ValueError("Unknown diet specification")
        title = r["slug"].replace("-", " ").title()
        data = {**r, "bounds": all_bounds(r), "citation": citation(r)}
        summary = f"Computable {r['category']} constraints for {title}."
    family = identifier.split("-")[0]
    return dict(
        id=identifier,
        title=title,
        type=family,
        type_name={"KSP": "Standard Practice", "KHB": "Handbook", "KDP": "Diet Protocol"}[family],
        rev="NC",
        status="DRAFT",
        date="2026-12-14",
        derivation="first_party_policy",
        summary=summary,
        uri="kf:spec:" + identifier.lower(),
        references=[
            dict(ref=r, internal=True) for r in (["KSP-0001"] if family == "KSP" else ["KSP-0008"])
        ],
        source=SOURCE,
        source_sha256=sha256(
            files("packages.core.diets").joinpath("seed_data/protocols.json").read_bytes()
        ).hexdigest(),
        data=data,
    )
