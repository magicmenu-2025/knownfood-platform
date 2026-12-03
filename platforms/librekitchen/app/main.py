from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from starlette.responses import JSONResponse, Response

from app.api.dags import router
from app.api.ops import router as ops_router
from app.api.personas import router as personas_router
from app.clients.knownfood import ConceptClient, KnownFoodClient
from app.config import Settings
from app.db.session import make_session_factory
from app.middleware.metering import MeteringMiddleware
from app.services.dag_linter import KnownFoodUnavailable
from app.services.dag_models import DagInputError, canonical_json


def create_app(settings: Settings | None = None, knownfood: ConceptClient | None = None) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        sessions = make_session_factory(config)
        # Metering holds a key lock while the endpoint uses the main connection pool.
        metering_sessions = make_session_factory(config)
        key = config.knownfood_api_key
        upstream = None
        if knownfood is None:
            upstream = KnownFoodClient(
                config.knownfood_api_url,
                key.get_secret_value() if key else None,
                config.knownfood_concept_path,
                profile_path=config.knownfood_profile_path,
            )
        app.state.stream_engine = create_async_engine(config.database_url, poolclass=NullPool)
        app.state.sessions = sessions
        app.state.metering_sessions = metering_sessions
        app.state.knownfood = upstream or knownfood
        try:
            yield
        finally:
            if upstream:
                await upstream.aclose()
            await app.state.stream_engine.dispose()
            engine = sessions.kw["bind"]
            await engine.dispose()
            await metering_sessions.kw["bind"].dispose()

    app = FastAPI(title="LibreKitchen Recipe Commons", version="0.4.0", lifespan=lifespan)
    app.state.settings = config
    app.add_middleware(MeteringMiddleware)
    app.include_router(router)
    app.include_router(personas_router)
    app.include_router(ops_router)

    @app.exception_handler(ValidationError)
    async def invalid_model(_request: Request, error: ValidationError) -> JSONResponse:
        return JSONResponse({"detail": {"code": "INVALID_CONSTRAINTS"}}, status_code=422)

    @app.get("/healthz")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.exception_handler(RequestValidationError)
    async def request_error(request: Request, error: RequestValidationError) -> Response:
        for issue in error.errors():
            original = issue.get("ctx", {}).get("error")
            if isinstance(original, DagInputError):
                return JSONResponse({"detail": original.detail}, status_code=422)
        try:
            canonical_json(error.errors())
        except (TypeError, ValueError):
            errors = [
                {"type": item["type"], "loc": item["loc"], "msg": item["msg"]}
                for item in error.errors()
            ]
            return JSONResponse({"detail": errors}, status_code=422)
        return await request_validation_exception_handler(request, error)

    @app.exception_handler(DagInputError)
    async def dag_error(_request: Request, error: DagInputError) -> JSONResponse:
        return JSONResponse({"detail": error.detail}, status_code=422)

    @app.exception_handler(IntegrityError)
    async def constraint_error(_request: Request, error: IntegrityError) -> JSONResponse:
        if getattr(error.orig, "sqlstate", None) != "23505":
            raise error
        return JSONResponse({"detail": {"code": "ALREADY_EXISTS"}}, status_code=409)

    @app.exception_handler(KnownFoodUnavailable)
    async def knownfood_error(_request: Request, error: KnownFoodUnavailable) -> JSONResponse:
        return JSONResponse(
            {"detail": {"code": "KNOWNFOOD_UNAVAILABLE", "message": str(error)}}, status_code=503
        )

    return app


app = create_app()
