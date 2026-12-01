from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session


def session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as db, db.begin():
        yield db


DB = Annotated[Session, Depends(session)]

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_principal(
    request: Request,
    _key: Annotated[str | None, Security(API_KEY_HEADER)],
) -> None:
    if request.state.principal is None:
        raise HTTPException(401, "X-API-Key required")
