"""Stateless MCP Streamable HTTP endpoint with JSON responses."""

import json
from typing import Any, cast
from uuid import UUID

from fastapi import HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, TypeAdapter, ValidationError

from packages.mcp.diets import TOOLS as DIET_TOOLS
from services.gateway import jobs, plating_tools
from services.gateway.authoring import AuditRequest, SynthesisRequest
from services.gateway.main import physics_audit, synthesis
from services.gateway.upstream import call, credentials
from services.physics.calculators import diagnose, simulate
from services.physics.models import Simulation, Taste

SIMULATOR: TypeAdapter[Simulation] = TypeAdapter(cast("type[Simulation]", Simulation))


def authoring_schema(model: type[BaseModel]) -> dict[str, Any]:
    schema = model.model_json_schema()
    definitions = schema.pop("$defs", {})
    return {
        "type": "object",
        "$defs": definitions,
        "oneOf": [
            schema,
            {
                "type": "object",
                "properties": {
                    "job_id": {"type": "string", "format": "uuid"},
                    "job_token": {"type": "string", "maxLength": 100},
                },
                "required": ["job_id", "job_token"],
                "additionalProperties": False,
            },
        ],
    }


TOOLS = {
    **{name: (builder.__doc__, model.model_json_schema()) for name,(model,builder,_) in DIET_TOOLS.items()},
    **plating_tools.TOOLS,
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
        authoring_schema(AuditRequest),
    ),
    "knowing_food_synthesize_dag": (
        "Generate a recipe plan and inspect its verification trace.",
        authoring_schema(SynthesisRequest),
    ),
    "knowing_food_diagnose_taste": (
        "Compute a corrective tasting trial.",
        Taste.model_json_schema(),
    ),
    "knowing_food_simulate_physics": (
        "Calculate a culinary physics reference estimate.",
        {"type": "object", **SIMULATOR.json_schema()},
    ),
}


async def dispatch(rpc: dict[str, Any], request: Request) -> dict[str, Any] | Response:
    if request.headers.get("origin") not in {None, "https://knowing.food"}:
        raise HTTPException(403, "Unrecognized MCP browser origin")
    identifier = rpc.get("id")
    envelope = {"jsonrpc": "2.0", "id": identifier}
    result: dict[str, Any]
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
            if name in DIET_TOOLS:
                _, builder, path = DIET_TOOLS[name]
                response = await call("food","POST","/v1/diets/"+path,headers=credentials(request),payload=builder(args))
                data = response.json()
                if "clinical_governance" not in data:
                    raise ValueError("Diet service returned no clinical governance")
                if not response.is_success:
                    return envelope | {"result":{"content":[{"type":"text","text":json.dumps(data)}],"isError":True}}
            elif name in plating_tools.PATHS:
                data = await plating_tools.execute(name, args, request)
            elif name == "knowing_food_search":
                if set(args) != {"q"} or not isinstance(args["q"], str) or len(args["q"]) > 200:
                    raise ValueError("Expected a search query of at most 200 characters")
                response = await call(
                    "food", "GET", "/v1/search", params=args, headers=credentials(request)
                )
                if not response.is_success:
                    raise HTTPException(response.status_code, "Search unavailable")
                data = response.json()
            elif name in {"knowing_food_audit_recipe", "knowing_food_synthesize_dag"} and set(
                args
            ) == {"job_id", "job_token"}:
                if not isinstance(args["job_token"], str) or not isinstance(args["job_id"], str):
                    raise ValueError("Expected a job id and token")
                data = jobs.fetch(UUID(args["job_id"]), args["job_token"])
            elif name == "knowing_food_audit_recipe":
                data = await physics_audit(AuditRequest.model_validate(args), request)
            elif name == "knowing_food_synthesize_dag":
                data = await synthesis(SynthesisRequest.model_validate(args), request)
            elif name == "knowing_food_diagnose_taste":
                data = diagnose(Taste.model_validate(args))
            else:
                data = simulate(SIMULATOR.validate_python(args))
            if isinstance(data, JSONResponse):
                data = json.loads(bytes(data.body))
            result = {"content": [{"type": "text", "text": json.dumps(data)}], "isError": False}
        except (HTTPException, ValueError, ValidationError) as exc:
            message = str(exc)[:900]
            if name in DIET_TOOLS:
                message=json.dumps({"detail":"Diet tool request failed","clinical_governance":{
                    "clinical_disclaimer":"Review the clinical input before use.","requires_rd_supervision":True,
                    "evidence_citations":[],"calculation_trace":[]}})
            result = {"content": [{"type": "text", "text": message}], "isError": True}
    else:
        return envelope | {"error": {"code": -32601, "message": "Unknown method"}}
    return envelope | {"result": result}
