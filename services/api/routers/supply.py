from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response

from packages.core.enums import ApiTier
from packages.core.schemas.supply import (
    LOT_CODE_PATTERN,
    OfferSearch,
    OfferSearchResult,
    SupplierOfferV1,
    TraceabilityEventV1,
    TraceabilityLot,
)
from packages.core.supply import (
    WriteResult,
    lot_events,
    search_offers,
    store_offer,
    store_traceability_event,
)
from services.api.dependencies import DB, require_principal

router = APIRouter(prefix="/v1", tags=["Supply and traceability"])


def require_supply_writer(request: Request) -> None:
    if request.state.principal.tier != ApiTier.ENTERPRISE:
        raise HTTPException(403, "An enterprise API key is required to submit supply records")


WRITE_AUTH = [Depends(require_principal), Depends(require_supply_writer)]
WRITE_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {"description": "Existing identical record"},
    409: {"description": "Record ID already used by a different payload"},
}


def _set_write_status(response: Response, result: WriteResult) -> None:
    if result == "conflict":
        raise HTTPException(409, "Record ID already used by a different payload")
    if result == "replayed":
        response.status_code = 200


@router.post("/offers", status_code=201, dependencies=WRITE_AUTH, responses=WRITE_RESPONSES)
def create_offer(offer: SupplierOfferV1, db: DB, response: Response) -> SupplierOfferV1:
    _set_write_status(response, store_offer(db, offer))
    return offer


@router.post("/offers/search")
def find_offers(query: OfferSearch, db: DB) -> OfferSearchResult:
    return OfferSearchResult(
        results=[SupplierOfferV1.model_construct(root=row) for row in search_offers(db, query)]
    )


@router.post(
    "/traceability/events", status_code=201, dependencies=WRITE_AUTH, responses=WRITE_RESPONSES
)
def create_traceability_event(
    event: TraceabilityEventV1, db: DB, response: Response
) -> TraceabilityEventV1:
    _set_write_status(response, store_traceability_event(db, event))
    return event


@router.get("/traceability/lots/{tlc}", dependencies=[Depends(require_principal)])
def get_traceability_lot(
    tlc: Annotated[str, Path(pattern=LOT_CODE_PATTERN)],
    db: DB,
    response: Response,
    tlc_source_uri: str | None = None,
) -> TraceabilityLot:
    events = lot_events(db, tlc, tlc_source_uri)
    if not events:
        raise HTTPException(404, "Traceability lot not found")
    response.headers["Cache-Control"] = "private, no-store"
    return TraceabilityLot(
        traceability_lot_code=tlc,
        events=[TraceabilityEventV1.model_construct(root=row) for row in events],
    )
