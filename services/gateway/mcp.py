"""Stateless MCP Streamable HTTP endpoint with JSON responses."""

import json

from fastapi import HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import TypeAdapter, ValidationError

from services.gateway.authoring import AuditRequest, SynthesisRequest
from services.gateway.main import physics_audit, synthesis
from services.gateway.upstream import call, credentials
from services.physics.calculators import diagnose, simulate
from services.physics.models import Simulation, Taste

TOOLS = {
    "knowing_food_search": (
        "Search canonical food products.",
        {
            "type": "object",
            "additionalProperties": False,
            "properties": {"q": {"type": "string", "maxLength": 200}},
            "required": ["q"],
        },
    ),
    "knowing_food_audit_recipe": (
        "Audit a recipe plan under KSP-0007.",
        AuditRequest.model_json_schema(),
    ),
    "knowing_food_synthesize_dag": (
        "Generate a recipe plan and inspect its verification trace.",
        SynthesisRequest.model_json_schema(),
    ),
    "knowing_food_diagnose_taste": (
        "Compute a corrective tasting trial.",
        Taste.model_json_schema(),
    ),
    "knowing_food_simulate_physics": (
        "Calculate a culinary physics reference estimate.",
        TypeAdapter(Simulation).json_schema(),
    ),
}


async def dispatch(rpc: dict, request: Request):
    identifier = rpc.get("id")
    envelope = {"jsonrpc": "2.0", "id": identifier}
    method = rpc.get("method")
    if rpc.get("jsonrpc") != "2.0" or not isinstance(method, str):
        return envelope | {"error": {"code": -32600, "message": "Invalid request"}}
    if not isinstance(rpc.get("params", {}), dict):
        return envelope | {"error": {"code": -32602, "message": "Expected parameter object"}}
    if method.startswith("notifications/") and "id" not in rpc:
        return Response(status_code=202)
    if method == "initialize":
        supported = ("2025-11-25", "2025-06-18", "2025-03-26")
        requested = (rpc.get("params") or {}).get("protocolVersion")
        result = {
            "protocolVersion": requested if requested in supported else supported[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "knowing-food", "version": "1.1.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {
            "tools": [
                {"name": k, "description": d, "inputSchema": s} for k, (d, s) in TOOLS.items()
            ]
        }
    elif method == "tools/call":
        params = rpc.get("params")
        if (
            not isinstance(params, dict)
            or params.get("name") not in TOOLS
            or not isinstance(params.get("arguments", {}), dict)
        ):
            return envelope | {"error": {"code": -32602, "message": "Invalid tool call"}}
        name = params["name"]
        args = params.get("arguments", {})
        try:
            if name == "knowing_food_search":
                if set(args) != {"q"} or not isinstance(args["q"], str) or len(args["q"]) > 200:
                    raise ValueError("Expected a search query of at most 200 characters")
                response = await call(
                    "food", "GET", "/v1/search", params=args, headers=credentials(request)
                )
                if not response.is_success:
                    raise HTTPException(response.status_code, "Search unavailable")
                data = response.json()
            elif name == "knowing_food_audit_recipe":
                data = await physics_audit(AuditRequest.model_validate(args), request)
            elif name == "knowing_food_synthesize_dag":
                data = await synthesis(SynthesisRequest.model_validate(args), request)
            elif name == "knowing_food_diagnose_taste":
                data = diagnose(Taste.model_validate(args))
            else:
                data = simulate(TypeAdapter(Simulation).validate_python(args))
            if isinstance(data, JSONResponse):
                data = json.loads(bytes(data.body))
            result = {"content": [{"type": "text", "text": json.dumps(data)}], "isError": False}
        except (HTTPException, ValueError, ValidationError) as exc:
            result = {"content": [{"type": "text", "text": str(exc)[:900]}], "isError": True}
    else:
        return envelope | {"error": {"code": -32601, "message": "Unknown method"}}
    return envelope | {"result": result}
