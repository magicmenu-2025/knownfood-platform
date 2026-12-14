"""Scope bits are part of the random credential whose complete value is hashed."""

import secrets
from collections.abc import Set
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Scope = Literal[
    "food:read", "dags:read", "dags:write", "physics:synthesize", "kitchen:ops", "rd:review"
]
SCOPES: tuple[Scope, ...] = (
    "food:read",
    "dags:read",
    "dags:write",
    "physics:synthesize",
    "kitchen:ops",
    "rd:review",
)
PUBLIC_SCOPES = SCOPES[:-1]


class KeyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scopes: set[Scope] = Field(default_factory=lambda: set(PUBLIC_SCOPES), min_length=1)


def issue_token(scopes: Set[str]) -> str:
    mask = sum(1 << i for i, name in enumerate(SCOPES) if name in scopes)
    return f"kf_v1.{mask:x}.{secrets.token_urlsafe(32)}"


def verified_scopes(token: str, reviewer: bool) -> frozenset[str]:
    # Call only after matching the full SHA-256 digest against an active database row.
    if token.startswith("kf_v1."):
        mask = int(token.split(".")[1], 16)
        return frozenset(
            name
            for i, name in enumerate(SCOPES)
            if mask & (1 << i) and (name != "rd:review" or reviewer)
        )
    return frozenset(
        ("food:read", "dags:read", "physics:synthesize") + (("rd:review",) if reviewer else ())
    )
