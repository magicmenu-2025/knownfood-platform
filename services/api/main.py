import json
import logging
import os
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mangum import Mangum
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import RequestResponseEndpoint

from packages.core.db import database_url
from services.api.auth.meter import AdmissionError, admit, finish
from services.api.dependencies import DB
from services.api.routers import (
    diets,
    keys,
    plating,
    products,
    recalls,
    resolve,
    reviews,
    search,
    sitemap,
)


class JsonLog(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        envelope = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        return json.dumps(
            {
                **envelope,
                **{
                    key: getattr(record, key)
                    for key in ("meter_event", "http")
                    if hasattr(record, key)
                },
            }
        )


LOG = logging.getLogger("knownfood")
handler_log = logging.StreamHandler()
handler_log.setFormatter(JsonLog())
LOG.addHandler(handler_log)
LOG.setLevel(logging.INFO)
LOG.propagate = False


def create_app(engine: Engine | None = None, *, odbl_engine: Engine | None = None) -> FastAPI:
    app = FastAPI(
        title="Knowing Food API",
        version="1.0.0",
        description="Canonical US retail and foodservice product data, provenance and resolution.",
    )
    app.state.engine = (
        engine if engine is not None else create_engine(database_url(), pool_pre_ping=True)
    )
    odbl_url = os.getenv("ODBL_FALLBACK_DATABASE_URL")
    app.state.odbl_engine = (
        odbl_engine
        if odbl_engine is not None
        else (create_engine(odbl_url, pool_pre_ping=True) if odbl_url else None)
    )

    @app.middleware("http")
    async def authenticate(request: Request, call_next: RequestResponseEndpoint) -> Response:
        path, method = request.url.path, request.method
        key = request.headers.get("X-API-Key")
        authorization = request.headers.get("Authorization")
        if authorization:
            scheme, _, token = authorization.partition(" ")
            if scheme.lower() != "bearer" or not token or (key and key != token):
                return JSONResponse({"detail": "Invalid authorization"}, status_code=401)
            key = token
        sitemap_read = method == "GET" and path.startswith("/v1/sitemap/")
        if sitemap_read:
            key = None
        issuance = path == "/v1/keys" and method == "POST"
        diet_path = path == "/v1/diets" or path.startswith("/v1/diets/")
        protected = diet_path or any(
            (path.startswith("/v1/resolve/"), path.endswith("/reviews"), path == "/v1/keys/usage")
        )
        event = None
        request.state.principal = None
        if path.startswith("/v1/") and method != "OPTIONS" and not issuance:
            if protected and not key:
                return JSONResponse({"detail": "X-API-Key required"}, status_code=401)
            if key:
                try:
                    batch_size = None
                    if method == "POST" and path == "/v1/resolve/batch":
                        try:
                            payload = await request.json()
                        except (ValueError, UnicodeError):
                            payload = None
                        if isinstance(payload, dict):
                            lines = payload.get("items", payload.get("identifiers"))
                            if isinstance(lines, list):
                                batch_size = len(lines)
                    principal, event = await run_in_threadpool(
                        admit,
                        app.state.engine,
                        key,
                        f"{method} {path}",
                        path != "/v1/keys/usage",
                        batch_size,
                    )
                    request.state.principal = principal
                except AdmissionError as exc:
                    headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after else {}
                    return JSONResponse(
                        {"detail": exc.reason}, status_code=exc.status, headers=headers
                    )
                except SQLAlchemyError:
                    return JSONResponse(
                        {"detail": "Authentication service unavailable"}, status_code=503
                    )
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            if issuance or key or path.endswith("/reviews"):
                response.headers["Cache-Control"] = "private, no-store"
            if path.startswith(("/v1/plating/", "/v1/pairings/", "/v1/knowledge/")):
                response.headers["X-Data-License"] = "PUBLIC_FACTUAL_CLEAN"
                response.headers["X-Data-Attribution"] = "Knowing Food, KHB-0004"
            return response
        finally:
            if event is not None:
                try:
                    await run_in_threadpool(finish, app.state.engine, event, status)
                except SQLAlchemyError:
                    LOG.error(
                        "meter_status_update_failed", extra={"http": {"request_id": str(event)}}
                    )
            LOG.info(
                "http_request", extra={"http": {"method": method, "path": path, "status": status}}
            )

    @app.exception_handler(ValueError)
    async def invalid_measurement(request: Request, exc: ValueError) -> JSONResponse:
        if not request.url.path.startswith(("/v1/plating/", "/v1/pairings/")):
            raise exc
        return JSONResponse({"detail": str(exc)}, status_code=422)

    origins = [
        value.strip()
        for value in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
        if value.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization", "X-API-Key"],
        expose_headers=["X-Data-License", "X-Data-Attribution", "Retry-After"],
    )

    @app.middleware("http")
    async def diet_governance(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path != "/v1/diets" and not request.url.path.startswith("/v1/diets/"):
            return await call_next(request)
        try:
            response = await call_next(request)
            if response.status_code < 400:
                return response
            raw = b"".join([part async for part in response.body_iterator])  # type: ignore[attr-defined]
            payload = json.loads(raw)
            # Validation details can contain patient data supplied by the caller.
            detail = payload.get("detail")
            if not isinstance(detail, str):
                detail = "Invalid diet request"
            status = response.status_code
            headers = {k:v for k,v in response.headers.items() if k not in {"content-length","content-type"}}
        except (ValueError, KeyError, TypeError, AttributeError):
            status, detail, headers = 422, "Invalid or unsupported diet input", {}
        headers["Cache-Control"] = "private, no-store"
        return JSONResponse({"detail": detail, "clinical_governance": {
            "clinical_disclaimer": "Evaluation unavailable. Review the request before clinical use.",
            "requires_rd_supervision": True, "evidence_citations": [], "calculation_trace": [],
        }},status_code=status,headers=headers)

    @app.middleware("http")
    async def legacy_domain(request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        domain = request.scope.get("aws.event", {}).get("requestContext", {}).get("domainName")
        if domain == "api.knownfood.org":
            response.headers["Deprecation"] = "true"
            response.headers["Sunset"] = "Sun, 31 Dec 2028 23:59:59 GMT"
            response.headers.append(
                "Link", '<https://api.knowing.food/docs>; rel="successor-version"'
            )
        return response

    @app.get("/v1/specs/{identifier}",tags=["Specifications"])
    def diet_specification(identifier: str) -> dict[str, object]:
        from fastapi import HTTPException

        from packages.core.diets.specifications import IDS, specification

        if identifier.upper() not in IDS:
            raise HTTPException(404,"Unknown diet specification")
        return specification(identifier.upper())

    @app.get("/health", tags=["Health"])
    def health(db: DB) -> Response:
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse({"status": "unavailable"}, status_code=503)
        return JSONResponse({"status": "ok"})

    for module in (diets, keys, plating, products, recalls, resolve, reviews, search, sitemap):
        app.include_router(module.router)
    return app


app = create_app()
handler = Mangum(app)
