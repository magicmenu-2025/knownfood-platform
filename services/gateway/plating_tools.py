"""Expose the food service's metered routes over MCP using its pinned OpenAPI contract."""

import json
from typing import Any

from fastapi import HTTPException, Request

from .upstream import CONTRACTS, call, credentials

PATHS = {
    "compose_plate_pairing": ("POST", "/v1/pairings/compose"),
    "audit_plate_pairing": ("POST", "/v1/pairings/audit"),
    "specify_plating_dag": ("POST", "/v1/plating/specify"),
    "audit_plated_dish": ("POST", "/v1/plating/audit"),
    "simulate_plating_physics": ("POST", "/v1/plating/simulate"),
    "lookup_debunked_myths": ("GET", "/v1/knowledge/myths"),
}


def schema(path: str, method: str) -> dict[str, Any]:
    operation = CONTRACTS["food"]["paths"][path][method.lower()]
    if method == "GET":
        return {
            "type": "object",
            "properties": {k: {"type": "string"} for k in ("domain", "verdict")},
            "additionalProperties": False,
        }
    root = operation["requestBody"]["content"]["application/json"]["schema"]
    definitions: dict[str, Any] = {}

    def visit(value: Any) -> Any:
        if isinstance(value, dict):
            if "$ref" in value:
                name = value["$ref"].split("/")[-1]
                if name not in definitions:
                    definitions[name] = {}
                    definitions[name] = visit(CONTRACTS["food"]["components"]["schemas"][name])
                return {"$ref": "#/$defs/" + name}
            return {k: visit(v) for k, v in value.items()}
        if isinstance(value, list):
            return [visit(v) for v in value]
        if isinstance(value, str):
            return value.replace("#/components/schemas/", "#/$defs/")
        return value

    return {"type": "object", **visit(root), "$defs": definitions}


TOOLS = {
    name: (name.replace("_", " ").capitalize(), schema(path, method))
    for name, (method, path) in PATHS.items()
}


async def execute(name: str, args: dict[str, Any], request: Request) -> Any:
    method, path = PATHS[name]
    if method == "GET" and (
        set(args) - {"domain", "verdict"} or any(not isinstance(v, str) for v in args.values())
    ):
        raise ValueError("Expected optional domain and verdict filters")
    response = await call(
        "food",
        method,
        path,
        headers=credentials(request),
        params=args if method == "GET" else None,
        payload=args if method == "POST" else None,
    )
    if not response.is_success:
        raise HTTPException(response.status_code, response.text[:500])
    return json.loads(response.content)
