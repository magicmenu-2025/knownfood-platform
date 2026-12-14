"""Public Knowing Food gateway. Existing domain services keep their own databases."""

import asyncio
import hashlib
import os
from datetime import UTC, datetime, timedelta
from functools import cache
from typing import Any
from uuid import UUID

import boto3
from botocore.exceptions import ClientError
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mangum import Mangum
from pydantic import ValidationError

from services.gateway import jobs
from services.gateway.authoring import (
    AuditRequest,
    SynthesisRequest,
    audit,
    audit_catalog,
    audit_record,
    synthesize,
)
from services.gateway.upstream import (
    CONTRACTS,
    call,
    combined_schema,
    credentials,
    headers_for,
    relay,
)
from services.physics.calculators import diagnose, simulate
from services.physics.cases import CASES, case_graph
from services.physics.gate import CulinaryPhysicsGate
from services.physics.models import Collagen, KitchenContext, Lethality, Pan, Simulation, Taste

app = FastAPI(
    title="Knowing Food API", version="1.1.0", servers=[{"url": "https://api.knowing.food"}]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://knowing.food"],
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-API-Key",
        "MCP-Protocol-Version",
        "X-Job-Token",
        "Prefer",
    ],
    expose_headers=["X-Data-License", "X-Data-Attribution", "X-Canonical-Id", "Retry-After"],
)
GATE = CulinaryPhysicsGate()


@app.exception_handler(ValueError)
async def invalid(request: Request, exc: ValueError):
    detail = (
        exc.errors(include_input=False, include_context=False)
        if isinstance(exc, ValidationError)
        else str(exc)
    )
    return JSONResponse({"detail": detail}, status_code=422)


@app.middleware("http")
async def private_requests(request: Request, call_next):
    response = await call_next(request)
    if (
        request.method != "GET"
        or request.headers.get("authorization")
        or request.headers.get("x-api-key")
    ):
        response.headers["Cache-Control"] = "private, no-store"
    if request.headers.get("x-kf-legacy-host") in {"api.knownfood.org", "api.librekitchen.org"}:
        response.headers["Deprecation"] = "true"
        response.headers["Sunset"] = "Sun, 31 Dec 2028 23:59:59 GMT"
        response.headers.append("Link", '<https://api.knowing.food/docs>; rel="successor-version"')
    return response


def model_budget(request: Request):
    table = os.getenv("PHYSICS_DEMO_TABLE")
    if not table and os.getenv("PHYSICS_MODEL_ID"):
        raise HTTPException(503, "Model rate limiter unavailable")
    if not table:
        return
    now = datetime.now(UTC)
    peer = request.client.host if request.client else "unknown"
    peer_hash = hashlib.sha256(peer.encode()).hexdigest()
    day = now.strftime("%Y-%m-%d")
    ttl = str(int((now + timedelta(days=2)).timestamp()))
    try:
        client = boto3.client("dynamodb", region_name="us-east-1")
        client.transact_write_items(
            TransactItems=[
                {
                    "Update": {
                        "TableName": table,
                        "Key": {"id": {"S": f"{day}/{identifier}"}},
                        "UpdateExpression": "SET expires_at = :ttl ADD requests :one",
                        "ConditionExpression": "attribute_not_exists(requests) OR requests < :limit",
                        "ExpressionAttributeValues": {
                            ":ttl": {"N": ttl},
                            ":one": {"N": "1"},
                            ":limit": {"N": str(limit)},
                        },
                    }
                }
                for identifier, limit in ((peer_hash, 20), ("total", 300))
            ]
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "TransactionCanceledException":
            raise HTTPException(429, "Daily recipe model limit reached") from exc
        raise HTTPException(503, "Model rate limiter unavailable") from exc


async def require_scope(headers, scope):
    if not headers:
        raise HTTPException(401, "A scoped API key is required")
    result = await call("food", "GET", "/v1/keys/usage", headers=headers)
    if not result.is_success:
        raise HTTPException(result.status_code, "Credential unavailable or invalid")
    if scope not in result.json().get("scopes", []):
        raise HTTPException(403, "Missing scope " + scope)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/physics/simulate", tags=["Physics"])
def physics_simulate(payload: Simulation, curve: bool = False):
    result = simulate(payload)
    if isinstance(payload, Pan):
        result["water_load_g"] = payload.surface_water_g
    if curve and isinstance(payload, (Lethality, Collagen)):
        protein = payload.product if isinstance(payload, Lethality) else "chicken_5pct_fat"
        first = 136 if protein == "chicken_5pct_fat" else 130
        dwell = [
            {
                "x": t,
                "y": simulate(
                    Lethality(calculator="fsis_lethality", product=protein, core_temp_f=t)
                )["minimum_hold_min"],
            }
            for t in range(first, 166)
        ]
        collagen = [
            {
                "x": t,
                "y": simulate(Collagen(calculator="collagen_arrhenius", temp_c=(t - 32) / 1.8))[
                    "estimated_hours_to_80pct"
                ],
            }
            for t in range(180, 213)
        ]
        result["curves"] = [
            {
                "title": "FSIS reference dwell at the coldest core",
                "xUnit": "°F",
                "yUnit": "min",
                "points": dwell,
            },
            {
                "title": "Modeled time to 80% collagen hydrolysis",
                "xUnit": "°F",
                "yUnit": "hr",
                "points": collagen,
            },
        ]
    return result


@app.post("/v1/physics/diagnose-taste", tags=["Physics"])
def physics_diagnose(payload: Taste):
    return diagnose(payload)


@app.get("/v1/physics/cases", tags=["Physics"])
def cases():
    return [{"slug": slug, "title": case[0]} for slug, case in CASES.items()]


@app.get("/v1/physics/cases/{slug}", tags=["Physics"])
def case(slug: str, flawed: bool = False):
    if slug not in CASES:
        raise HTTPException(404, "Case not found")
    return case_graph(slug, flawed).model_dump(exclude_none=True, exclude_unset=True)


async def model_job(payload, request, headers):
    pending = await jobs.submit(payload, headers)
    if "respond-async" not in request.headers.get("prefer", ""):
        for _ in range(7):
            await asyncio.sleep(2)
            result = jobs.fetch(UUID(pending["job_id"]), pending["job_token"])
            if result.get("status") not in {"QUEUED", "RUNNING"}:
                return result
    return JSONResponse(pending, status_code=202, headers={"Retry-After": "2"})


@app.get("/v1/physics/jobs/{job_id}", tags=["Physics"])
def job_status(job_id: UUID, request: Request):
    result = jobs.fetch(job_id, request.headers.get("x-job-token"))
    return JSONResponse(result, headers={"Cache-Control": "private, no-store"})


@app.post("/v1/physics/audit", tags=["Physics"])
async def physics_audit(payload: AuditRequest, request: Request):
    headers = credentials(request)
    if payload.recipe_text or payload.repair:
        model_budget(request)
        if os.getenv("PHYSICS_WORKER"):
            return await model_job(payload, request, headers)
    return await audit(payload, headers)


@app.post("/v1/dags/synthesize", tags=["Recipes"])
async def synthesis(payload: SynthesisRequest, request: Request):
    headers = credentials(request)
    if not payload.demo or headers:
        await require_scope(headers, "physics:synthesize")
    model_budget(request)
    if os.getenv("PHYSICS_WORKER"):
        return await model_job(payload, request, headers)
    return await synthesize(payload, headers)


@app.get("/v1/dags", include_in_schema=False)
async def list_recipes(request: Request):
    response = await call(
        "kitchen",
        "GET",
        "/v1/dags",
        headers=credentials(request),
        params=request.query_params.multi_items(),
    )
    if not response.is_success:
        return JSONResponse(response.json(), response.status_code, headers=headers_for(response))
    page = response.json()
    for record in page["items"]:
        report = audit_record(record, KitchenContext())
        record["revision"]["physics_audit"] = {
            key: report[key]
            for key in ("passed", "trust_tier_eligible", "violations", "missing_evidence")
        }
    headers = headers_for(response)
    headers.pop("etag", None)
    return JSONResponse(page, headers=headers)


@app.get("/v1/dags/{identifier}", include_in_schema=False)
async def read_recipe(identifier: str, request: Request):
    record, report, headers = await audit_catalog(
        identifier, credentials(request), KitchenContext(), request.query_params.multi_items()
    )
    record["revision"]["physics_audit"] = report
    headers["X-Canonical-Id"] = record["canonical_uri"]
    headers.pop("etag", None)
    return JSONResponse(record, headers=headers)


def register_upstreams():
    def handler(owner):
        async def upstream(request: Request):
            return await relay(owner, request)

        return upstream

    for owner, contract in CONTRACTS.items():
        for path, ops in contract["paths"].items():
            if path.startswith("/v1/"):
                app.add_api_route(
                    path,
                    handler(owner),
                    methods=[method.upper() for method in ops],
                    include_in_schema=False,
                )


register_upstreams()


@cache
def schema():
    return combined_schema(FastAPI.openapi(app))


app.openapi = schema


@app.post("/mcp", include_in_schema=False)
async def mcp(rpc: dict[str, Any], request: Request):
    from services.gateway.mcp import dispatch

    return await dispatch(rpc, request)


handler = Mangum(app, lifespan="off")
