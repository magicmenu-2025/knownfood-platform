"""Export verified original proposals under the published additive DAG revision contract."""

import hashlib
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from app.services.dag_models import canonical_json
from jsonschema import Draft202012Validator

from services.physics.gate import Dag, Json

SCHEMA = Path(__file__).parent / "contracts/dag.v1.1.json"
if not SCHEMA.is_file():
    SCHEMA = (
        Path(__file__).parents[2]
        / "apps/web/public/specifications/stack2/schemas/kff/dag.v1.1.json"
    )
VALIDATOR = Draft202012Validator(json.loads(SCHEMA.read_bytes()))


def export_revision(graph: Dag, audit: Json, name: str, license_id: str) -> Json:
    uri = audit["dag_id"]
    version = uri.rsplit("@", 1)[1]
    nodes = []
    for n in graph.nodes:
        item = n.model_dump(exclude_none=True, exclude_unset=True)
        state = {k: v for k, v in audit["node_states"][n.node_id].items() if v is not None}
        if state:
            item["physics_state"] = state
        nodes.append(item)
    edges = [e.model_dump(exclude_none=True, exclude_unset=True) for e in graph.edges]
    material = {"nodes": nodes, "edges": edges}
    title = name[:200]
    servings = next(n.servings for n in graph.nodes if n.type == "CONSUMPTION")
    hash_input = {
        "recipe_uri": uri.split("@")[0],
        "title": title,
        "description": "",
        "license": license_id,
        "semver": version,
        "base_servings": servings,
        "graph": material,
    }
    digest = hashlib.sha256(canonical_json(hash_input).encode()).hexdigest()
    revision = {
        "revision_id": str(uuid5(NAMESPACE_URL, uri + "/" + digest)),
        "recipe_uri": uri,
        "name": title,
        "version": version,
        "license": license_id,
        "content_hash_sha256": digest,
        "trust_tier": 1,
        "attestations": [],
        **material,
        "physics_audit": {
            k: audit[k] for k in ("passed", "trust_tier_eligible", "violations", "missing_evidence")
        },
    }
    error = next(VALIDATOR.iter_errors(revision), None)
    if error:
        raise ValueError(f"dag/v1.1 export failed at {error.json_path}: {error.message[:300]}")
    return revision
