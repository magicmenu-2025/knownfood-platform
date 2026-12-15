"""KSP-0009 scoring of measured or recorded axes. Each axis retains its own ceiling."""

from typing import Annotated

from pydantic import Field

from .colorimetry import Measurement


class VisualAxes(Measurement):
    V1: Annotated[int, Field(ge=0, le=12, strict=True)]
    V2: Annotated[int, Field(ge=0, le=10, strict=True)]
    V3: Annotated[int, Field(ge=0, le=10, strict=True)]
    V4: Annotated[int, Field(ge=0, le=10, strict=True)]
    V5: Annotated[int, Field(ge=0, le=8, strict=True)]


class PairingAxes(Measurement):
    P1: Annotated[int, Field(ge=0, le=12, strict=True)]
    P2: Annotated[int, Field(ge=0, le=10, strict=True)]
    P3: Annotated[int, Field(ge=0, le=8, strict=True)]
    P4: Annotated[int, Field(ge=0, le=10, strict=True)]
    P5: Annotated[int, Field(ge=0, le=10, strict=True)]


class Rubric(VisualAxes, PairingAxes):
    def total(self, hard_block: bool = False) -> int:
        return 0 if hard_block else sum(self.model_dump().values())
