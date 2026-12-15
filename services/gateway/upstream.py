"""Explicit dispatch to the two service owners, preserving identity and rights headers."""

import json
import os
import re
from copy import deepcopy
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.responses import Response

from services.gateway.namespace import IDENTIFIER, translate

ROOT = Path(__file__).parent / "contracts"
CONTRACTS = {key: json.loads((ROOT / f"{key}.json").read_bytes()) for key in ("food", "kitchen")}
ORIGINS = {
    "food": os.getenv("FOOD_ORIGIN", "https://api.knownfood.org"),
    "kitchen": os.getenv("KITCHEN_ORIGIN", "https://api.librekitchen.org"),
}
DAG_ID = re.compile(
    r"^(?:(?:lk|kf):dag:)?([a-z0-9]+(?:-[a-z0-9]+)*)(?:@([0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.-]+)?))?$"
)
RESPONSE_HEADERS = {
    "content-type",
    "cache-control",
    "retry-after",
    "etag",
    "last-modified",
    "content-disposition",
    "link",
}


def credentials(request: Request) -> dict[str, str]:
    legacy = request.headers.get("x-api-key")
    bearer = request.headers.get("authorization")
    if bearer:
        scheme, _, token = bearer.partition(" ")
        if scheme.lower() != "bearer" or not token or (legacy and legacy != token):
            raise HTTPException(401, "Invalid authorization")
        legacy = token
    return {"X-API-Key": legacy} if legacy else {}


async def call(
    owner: str,
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    params: Any = None,
    content: bytes | None = None,
    payload: Any = None,
) -> httpx.Response:
    if not path.startswith("/v1/") or any(c in path for c in ("..", "?", "#", "\\", "%")):
        raise HTTPException(422, "Invalid service path")
    origin = ORIGINS[owner]
    if owner == "food" and (path == "/v1/diets" or path.startswith("/v1/diets/")):
        # The legacy food front door forwards this family back to the unified gateway.
        origin = os.getenv("DIET_API_ORIGIN") or origin
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=False) as client:
            return await client.request(
                method,
                origin + path,
                headers=headers,
                params=params,
                content=content,
                json=payload,
            )
    except httpx.RequestError as exc:
        raise HTTPException(503, f"{owner.capitalize()} service unavailable") from exc


def headers_for(response: httpx.Response) -> dict[str, str]:
    return {
        k: v
        for k, v in response.headers.items()
        if k in RESPONSE_HEADERS
        or k.startswith(
            (
                "x-data-",
                "x-credit",
                "x-rate",
                "x-license",
                "x-quota",
                "x-attribution",
                "x-credits-",
                "x-canonical-",
            )
        )
    }


async def dag_record(
    identifier: str, headers: dict[str, str], params: Any = None
) -> tuple[dict[str, Any], dict[str, str]]:
    match = DAG_ID.fullmatch(identifier)
    if not match:
        raise HTTPException(422, "Invalid DAG identifier")
    query = httpx.QueryParams(params)
    if match[2]:
        if "semver" in query and query["semver"] != match[2]:
            raise HTTPException(422, "Conflicting recipe revisions")
        query = query.set("semver", match[2])
    r = await call(
        "kitchen", "GET", "/v1/dags/" + quote(match[1], safe=""), headers=headers, params=query
    )
    if not r.is_success:
        raise HTTPException(r.status_code, "Recipe lookup failed", headers=headers_for(r))
    record = r.json()
    record["canonical_uri"] = f"kf:dag:{record['slug']}@{record['revision']['semver']}"
    return record, headers_for(r)


def combined_schema(native: dict[str, Any]) -> dict[str, Any]:
    schema = deepcopy(native)
    schemas = schema.setdefault("components", {}).setdefault("schemas", {})
    schemes = schema["components"].setdefault("securitySchemes", {})
    schemes["BearerKey"] = {
        "type": "http",
        "scheme": "bearer",
        "description": "Scoped Knowing Food key",
    }
    for owner, source in CONTRACTS.items():
        # Prefix component names to preserve upstream schemas that share unqualified names.
        prefix = owner.capitalize()
        translated = json.loads(
            json.dumps(source).replace("#/components/schemas/", f"#/components/schemas/{prefix}")
        )
        schemas.update({prefix + k: v for k, v in translated["components"]["schemas"].items()})
        for path, methods in translated["paths"].items():
            if path.startswith("/v1/"):
                for method, operation in methods.items():
                    if "security" in operation:
                        operation["security"] = [{"BearerKey": []}, {"LegacyKey": []}]
                    schema["paths"].setdefault(path, {}).setdefault(method, operation)
    schemes["LegacyKey"] = {"type": "apiKey", "in": "header", "name": "X-API-Key"}
    schema["paths"]["/v1/keys"]["post"]["description"] = (
        "Issue a scoped key. Include an authorized reviewer bearer credential to delegate rd:review for the same identity."
    )
    schema["paths"]["/v1/dags/{slug_or_id}"]["get"]["description"] = (
        "Resolve a slug, UUID or pinned lk:dag:/kf:dag: alias. The canonical response includes X-Canonical-Id and revision.physics_audit."
    )
    return schema


async def relay(owner: str, request: Request) -> Response:
    headers = credentials(request)
    if request.headers.get("content-type"):
        headers["content-type"] = request.headers["content-type"]
    path = request.url.path
    content = await request.body()
    # Versioned v1 diet URIs and old conflict requests still belong to the kitchen service.
    if owner == "food" and (path == "/v1/diets" or path.startswith("/v1/diets/")):
        if request.query_params.get("edition") == "v1" or path.startswith(("/v1/diets/lk:", "/v1/diets/kf:")):
            owner = "kitchen"
        elif path == "/v1/diets/check-conflicts" and content:
            try:
                legacy_input = json.loads(content)
            except ValueError:
                legacy_input = None
            if isinstance(legacy_input, dict) and "linked_diet_uris" in legacy_input:
                owner = "kitchen"
    pinned_diet = None
    if owner == "kitchen":
        parts = path.split("/")
        if len(parts) > 3 and (identifier := IDENTIFIER.fullmatch(parts[3])):
            if (parts[2], identifier[1]) in {("runs", "run"), ("twins", "twin"), ("diets", "diet")}:
                parts[3] = identifier[2]
                if parts[2] == "diets":
                    parts[3], _, pinned_diet = parts[3].partition("@")
                path = "/".join(parts)
        if content and "application/json" in headers.get("content-type", ""):
            try:
                content = json.dumps(translate(json.loads(content), "lk")).encode()
            except (ValueError, UnicodeError):
                pass
    response = await call(
        owner,
        request.method,
        path,
        headers=headers,
        params=request.query_params.multi_items(),
        content=content,
    )
    output = headers_for(response)
    if headers.get("X-API-Key") or request.method != "GET":
        output["cache-control"] = "private, no-store"
    if (
        owner == "kitchen"
        and response.is_success
        and "application/json" in output.get("content-type", "")
        and response.content
    ):
        original = response.json()
        if pinned_diet and original.get("semver") != pinned_diet:
            raise HTTPException(404, "Diet revision unavailable")
        translated = translate(original, "kf")
        if isinstance(translated, dict) and translated.get("canonical_uri"):
            output["x-canonical-id"] = translated["canonical_uri"]
        if translated != original:
            output.pop("etag", None)
            return JSONResponse(translated, status_code=response.status_code, headers=output)
    return Response(response.content, status_code=response.status_code, headers=output)
