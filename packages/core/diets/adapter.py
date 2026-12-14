"""Produce an inspectable recipe variant and re-evaluate its material inputs."""

import hashlib
import json
from copy import deepcopy
from uuid import NAMESPACE_URL, uuid5

from packages.core.diets.cooked import CookingEvidence, cooked_facts
from packages.core.diets.evaluator import evaluate_product
from packages.core.models.base import JSONDict


def variant_revision(dag: JSONDict) -> None:
    """Assign a reproducible, unreviewed revision under the source recipe's declared license."""
    material = {"nodes": dag["nodes"], "edges": dag["edges"]}

    def canonical(value: object) -> object:
        if isinstance(value, float) and value.is_integer():
            return int(value)
        if isinstance(value, dict):
            return {key: canonical(item) for key, item in value.items()}
        if isinstance(value, list):
            return [canonical(item) for item in value]
        return value

    def digest(value: JSONDict) -> str:
        raw = json.dumps(
            canonical(value),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
        return hashlib.sha256(raw.encode()).hexdigest()

    version = dag["version"].split("-", 1)[0].split("+", 1)[0] + "-diet." + digest(material)[:12]
    uri = dag["recipe_uri"].split("@", 1)[0]
    servings = next(n["servings"] for n in dag["nodes"] if n["type"] == "CONSUMPTION")
    checksum = digest(
        {
            "recipe_uri": uri,
            "title": dag["name"],
            "description": "",
            "license": dag["license"],
            "semver": version,
            "base_servings": servings,
            "graph": material,
        }
    )
    qualified = uri + "@" + version
    dag.update(
        version=version,
        recipe_uri=qualified,
        content_hash_sha256=checksum,
        revision_id=str(uuid5(NAMESPACE_URL, qualified + "/" + checksum)),
        trust_tier=0,
        attestations=[],
    )


def evaluate_recipe(dag: JSONDict, stack: JSONDict, evidence: CookingEvidence) -> JSONDict:
    meal, nutrition, trace, missing = cooked_facts(dag, evidence)
    result = evaluate_product(meal, stack)
    if missing:
        result["blocking_reasons"].extend(
            dict(status="UNKNOWN", rule="cooked_nutrition", detail=m) for m in missing
        )
        if result["compatibility_status"] != "NON_COMPLIANT":
            result["compatibility_status"] = "UNKNOWN"
    gov = result["clinical_governance"]
    gov["calculation_trace"] = trace + gov["calculation_trace"]
    gov["evidence_citations"] = [
        *gov["evidence_citations"],
        "USDA Cooking Yields for Meat and Poultry, Release 2 (2014), measured mass equation",
        "USDA Table of Nutrient Retention Factors, Release 6 (2007)",
    ]
    return {**result, "cooked_nutrition": nutrition, "kitchen_mode": stack["kitchen_mode"]}


def adapt_recipe_dag(original: JSONDict, stack: JSONDict, evidence: CookingEvidence) -> JSONDict:
    before = evaluate_recipe(original, stack, evidence)
    dag = deepcopy(original)
    slugs = set(stack["protocol_slugs"])
    nodes = dag["nodes"]
    edges = dag["edges"]
    ids = {n["node_id"] for n in nodes}
    steps: list[JSONDict] = []

    def insert_after(
        node_id: str, suffix: str, uo: int, operation: str, capability: str, gate: str
    ) -> str:
        key = node_id + "-" + suffix
        while key in ids:
            key += "-v"
        ids.add(key)
        nodes.append(
            dict(
                node_id=key,
                type="PROCESS",
                uo_id=f"UO-{uo:02}",
                operation=operation,
                hardware_capability=capability,
                process_spec_ref=f"kf:spec:kps-{3200 + uo}",
                params={"completion_gate": gate},
            )
        )
        for e in edges:
            if (
                e["from_node_id"] == node_id
                and e.get("carries_mass", True)
                and e["type"] == "PRECEDES"
            ):
                e["from_node_id"] = key
        edges.append(dict(from_node_id=node_id, to_node_id=key, type="PRECEDES"))
        steps.append(dict(operation="insert", node_id=key, instruction=gate))
        return key

    cardiac = bool(slugs & {"heart-failure", "dash-standard", "dash-low-sodium"}) or any(
        s.startswith("mtm-") for s in slugs
    )
    renal = any(s.startswith(("ckd-", "renal-", "mtm-renal")) for s in slugs)
    portions = next(n["servings"] for n in nodes if n["type"] == "CONSUMPTION")
    oil_budget = 10.0 * portions
    records = dict(evidence.ingredients)
    for n in list(nodes):
        key = n["node_id"]
        if (
            n["type"] == "PROCESS"
            and n.get("uo_id") == "UO-10"
            and slugs & {"glp1-mod-gerd", "glp1-mod-nausea", "gastroparesis"}
        ):
            n.update(
                uo_id="UO-17",
                operation="COOK",
                hardware_capability="STEAM",
                process_spec_ref="kf:spec:kps-3217",
                params={
                    "completion_gate": "Verify cooked core temperature and tenderness before service."
                },
            )
            steps.append(
                dict(
                    operation="replace",
                    node_id=key,
                    instruction="Steam and verify fat per serving. Check cool service temperature.",
                )
            )
        if n["type"] != "INGREDIENT":
            continue
        name = n.get("concept_uri", "").removeprefix("kf:concept:")
        swap = None
        if name in {"garlic", "garlic-cloves", "onion"} and "ibs-low-fodmap-phase-1" in slugs:
            swap = "garlic-infused-oil" if name.startswith("garlic") else "scallion-greens"
        if renal and name in {
            "potassium-chloride",
            "salt-substitute",
            "inorganic-phosphate-additive",
        }:
            swap = "unsalted-herbs"
        if name == "dairy-creamer" and {"kosher", "iddsi-level-4-pureed"} <= slugs:
            swap = "kosher-pareve-broth"
        if swap:
            n["concept_uri"] = "kf:concept:" + swap
            records.pop(key, None)
            steps.append(
                dict(
                    operation="replace",
                    node_id=key,
                    instruction=f"Replace {name} with {swap}. Verify replacement facts.",
                )
            )
        if cardiac and name in {"salt", "added-salt", "table-salt"} and n.get("quantity"):
            n["quantity"] *= 0.5
            steps.append(
                dict(
                    operation="scale",
                    node_id=key,
                    factor=0.5,
                    instruction="Reduce added salt and verify sodium per serving.",
                )
            )
        if (
            name.endswith(("oil", "butter", "lard"))
            and n.get("si_unit") == "g"
            and slugs & {"glp1-mod-nausea", "glp1-mod-gerd"}
        ):
            amount = min(n["quantity"], oil_budget)
            oil_budget -= amount
            if amount != n["quantity"]:
                n["quantity"] = amount
                steps.append(
                    dict(
                        operation="scale",
                        node_id=key,
                        instruction="Limit total added lipid to 10 g per serving and evaluate total fat.",
                    )
                )
        if renal and name in {"potato", "potatoes", "peeled-potato"}:
            first = insert_after(
                key,
                "first-boil",
                15,
                "COOK",
                "INDUCTION",
                "Boil in water and discard cooking liquid.",
            )
            insert_after(
                first,
                "second-boil",
                15,
                "COOK",
                "INDUCTION",
                "Use fresh water, drain and verify the cooked potassium basis.",
            )
    sink = next(n["node_id"] for n in nodes if n["type"] == "CONSUMPTION")

    def finish(suffix: str, uo: int, op: str, cap: str, gate: str) -> None:
        sources = [
            e
            for e in edges
            if e["to_node_id"] == sink and e["type"] == "PRECEDES" and e.get("carries_mass", True)
        ]
        if not sources:
            return
        key = insert_after(sources[0]["from_node_id"], suffix, uo, op, cap, gate)
        for e in sources[1:]:
            e["to_node_id"] = key

    if cardiac:
        finish(
            "flavor-finish",
            28,
            "PORTION",
            "MANUAL_PREP",
            "Taste and adjust with a permitted acid or umami source; weigh all additions.",
        )
    if "iddsi-level-4-pureed" in slugs:
        finish(
            "puree",
            29,
            "BLEND",
            "BLEND",
            "KPS-620 / KKQ-620: puree, pass and stabilize with a verified pareve thickener as needed. Record binder mass. Check spoon tilt, cohesion and zero liquid separation at service.",
        )
    after_evidence = evidence
    if steps:
        # A former batch's post-process measurements and attestations cannot certify a new variant.
        for n in nodes:
            if n["type"] == "PROCESS":
                for field in ("output_mass_g", "yield_factor", "physics_state"):
                    n.pop(field, None)
        for field in (
            "content_hash_sha256",
            "attestations",
            "trust_tier",
            "revision_id",
            "physics_audit",
        ):
            dag.pop(field, None)
        if all(k in dag for k in ("license", "recipe_uri", "name", "version")):
            variant_revision(dag)
        after_evidence = CookingEvidence(ingredients=records)
    after = evaluate_recipe(dag, stack, after_evidence)
    score_a, score_b = before["GLP1CompatibilityScore"], after["GLP1CompatibilityScore"]
    lhs = before["cooked_nutrition"]["per_serving"]
    rhs = after["cooked_nutrition"]["per_serving"]
    delta = {
        k: rhs[k] - lhs[k] if rhs.get(k) is not None and lhs.get(k) is not None else None
        for k in sorted(set(lhs) | set(rhs))
    }
    return dict(
        kitchen_mode=stack["kitchen_mode"],
        variant=dag,
        culinary_changes=steps,
        patch=[{"op": "remove", "path": "/" + k} for k in sorted(original.keys() - dag.keys())]
        + [
            {"op": "replace" if k in original else "add", "path": "/" + k, "value": v}
            for k, v in dag.items()
            if k not in original or original[k] != v
        ],
        before=before,
        after=after,
        nutrition_delta=delta,
        score_delta=None if None in (score_a, score_b) else score_b - score_a,
        clinical_governance=after["clinical_governance"],
    )
