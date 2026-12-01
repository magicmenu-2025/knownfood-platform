from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

CORE = "canonical_core"
OFF = "odbl_isolated"
CLEAN = "license_tier <> 'ODBL_SHARE_ALIKE_ISOLATED'"
JSONDict = dict[str, Any]


class Base(DeclarativeBase):
    pass


class Identity:
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=sa.text("gen_random_uuid()"))


class Created:
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


def choices(cls: type[StrEnum]) -> sa.Enum:
    return sa.Enum(
        cls,
        values_callable=lambda enums: [v.value for v in enums],
        native_enum=False,
        create_constraint=True,
        validate_strings=True,
    )


def fk(table: str) -> sa.ForeignKey:
    return sa.ForeignKey(f"{CORE}.{table}.id")
