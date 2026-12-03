from app.db.models import ComplianceAssertion, Json, RunGraph
from app.services.dag_service import fail


def emit_intake(run: RunGraph, order_id: str, assertions: list[ComplianceAssertion]) -> Json:
    order = next((o for o in run.source_orders_jsonb if o["order_id"] == order_id), None)
    if not order:
        raise fail(404, "ORDER_NOT_FOUND")
    if not run.completed_at or run.status != "COMPLETED":
        raise fail(409, "RUN_NOT_COMPLETED")
    nodes = {n["id"] for n in run.merged_graph_jsonb["nodes"] if order_id in n["order_ids"]}
    allocations = {
        a["allocation_id"]
        for a in run.sourcing_plan_jsonb["allocations"]
        if order_id in a["order_quantities"]
    }
    nodes.update(
        r["receipt_node"]
        for r in run.receiving_traceability_refs_jsonb
        if r["allocation_id"] in allocations
    )
    components = []
    for name, value in sorted(order["nutrients"].items()):
        unit = {"calories": "kcal", "glycemic_load": "1"}.get(name, name.rsplit("_", 1)[-1])
        unit = "ug" if unit == "mcg" else unit
        components.append(
            {
                "code": {"coding": [{"system": "urn:librekitchen:nutrient", "code": name}]},
                "valueQuantity": {
                    "value": value,
                    "system": "http://unitsofmeasure.org",
                    "code": unit,
                    "unit": unit,
                },
            }
        )
    return {
        "resourceType": "Observation",
        "status": "final",
        "code": {
            "coding": [
                {"system": "urn:librekitchen:observation", "code": "prepared-meal-nutrients"}
            ]
        },
        "identifier": [{"system": f"urn:uuid:{run.id}", "value": order_id}],
        "effectiveDateTime": run.completed_at.isoformat(),
        **({"component": components} if components else {}),
        "extension": [
            {
                "url": "https://librekitchen.org/fhir/StructureDefinition/compliance-proof-sha256",
                "valueString": r.proof_hash_sha256,
            }
            for r in assertions
            if r.passed and r.run_node_id in nodes
        ],
    }
