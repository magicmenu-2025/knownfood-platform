"""Translate identifier fields at the HTTP boundary, preserving signed source documents."""

import re
from typing import Any

IDENTIFIER = re.compile(r"^(?:lk|kf):(dag|diet|run|twin):([\w.\-@]+)$")
FIELDS = {
    "canonical_uri",
    "dag_uri",
    "dag_id",
    "dag_revision",
    "recipe_uri",
    "diet_uri",
    "diet_uris",
    "linked_diet_uris",
    "run_graph_id",
    "librekitchen_run_graph_id",
    "kitchen_twin_id",
}
SIGNED_DOCUMENTS = {
    "diet_v1",
    "graph",
    "attestations",
    "attestation",
    "signature",
    "signed_payload",
}


def translate(data: Any, prefix: str, field: str | None = None) -> Any:
    if field in SIGNED_DOCUMENTS:
        return data
    if isinstance(data, dict):
        if {"diet_uri", "attestations"} <= data.keys() and data["attestations"]:
            return data
        return {key: translate(value, prefix, key) for key, value in data.items()}
    if isinstance(data, list):
        return [translate(item, prefix, field) for item in data]
    if field in FIELDS and isinstance(data, str) and (match := IDENTIFIER.fullmatch(data)):
        return f"{prefix}:{match[1]}:{match[2]}"
    return data
