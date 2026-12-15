"""CIELAB relative to a common reference white. REF-P19, ISO/CIE 11664-6."""

from math import atan2, cos, degrees, dist, exp, hypot, radians, sin, sqrt
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Measurement(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


Lightness = Annotated[float, Field(ge=0, le=100)]
Axis = Annotated[float, Field(ge=-160, le=160)]
Lab = tuple[Lightness, Axis, Axis]


def lrv(lightness: float) -> float:
    return 100 * (((lightness + 16) / 116) ** 3 if lightness > 8 else lightness * 27 / 24389)


def polar(a: float, b: float) -> tuple[float, float]:
    return hypot(a, b), degrees(atan2(b, a)) % 360


def de00(first: Lab, second: Lab) -> float:
    l1, a1, b1 = first
    l2, a2, b2 = second
    chroma = (hypot(a1, b1) + hypot(a2, b2)) / 2
    stretch = 1 + 0.5 * (1 - sqrt(chroma**7 / (chroma**7 + 25**7)))
    c1, h1 = polar(stretch * a1, b1)
    c2, h2 = polar(stretch * a2, b2)
    dc = c2 - c1
    delta = h2 - h1
    mean_h = (h1 + h2) / 2
    if c1 * c2 == 0:
        delta, mean_h = 0, h1 + h2
    elif abs(delta) > 180:
        delta += -360 if delta > 0 else 360
        mean_h += 180 if mean_h < 180 else -180
    dh = 2 * sqrt(c1 * c2) * sin(radians(delta / 2))
    mean_c = (c1 + c2) / 2
    mean_l = (l1 + l2) / 2 - 50
    t = (
        1
        - 0.17 * cos(radians(mean_h - 30))
        + 0.24 * cos(radians(2 * mean_h))
        + 0.32 * cos(radians(3 * mean_h + 6))
        - 0.20 * cos(radians(4 * mean_h - 63))
    )
    rot = (
        -2
        * sqrt(mean_c**7 / (mean_c**7 + 25**7))
        * sin(radians(60 * exp(-(((mean_h - 275) / 25) ** 2))))
    )
    dl = (l2 - l1) / (1 + 0.015 * mean_l**2 / sqrt(20 + mean_l**2))
    dc /= 1 + 0.045 * mean_c
    dh /= 1 + 0.015 * mean_c * t
    return sqrt(dl * dl + dc * dc + dh * dh + rot * dc * dh)


class Palette(Measurement):
    colors: list[Lab] = Field(min_length=2, max_length=12)
    area_pct: list[Annotated[float, Field(gt=0, le=100)]] = Field(min_length=2, max_length=12)
    gloss_varies: bool = False

    @model_validator(mode="after")
    def check_areas(self) -> "Palette":
        if len(self.colors) != len(self.area_pct) or abs(sum(self.area_pct) - 100) > 0.1:
            raise ValueError("Supply one area per color totaling 100 percent")
        return self

    def calculate(self) -> dict[str, object]:
        lightness = [lab[0] for lab in self.colors]
        chromas = [polar(*lab[1:]) for lab in self.colors]
        hues = sorted(h for c, h in chromas if c >= 18)
        arcs = [b - a for a, b in zip(hues, hues[1:], strict=False)]
        if hues:
            arcs.append(hues[0] + 360 - hues[-1])
        span = max(lightness) - min(lightness)
        neutral = not hues or max(arcs) >= 330
        return dict(
            goshiki_area_pass=len(self.area_pct) == 3
            and all(
                abs(x - y) <= 5
                for x, y in zip(sorted(self.area_pct, reverse=True), (70, 20, 10), strict=True)
            ),
            beige_field=span < 15 and all(c < 18 and 40 <= h <= 90 for c, h in chromas),
            monochrome_supported=neutral and span >= 45 and self.gloss_varies,
            quadratic_clash=len(arcs) == 4 and all(70 <= arc <= 110 for arc in arcs),
            ref_ids=["REF-P08", "REF-P26"],
            replication_caveat="Palette guidance depends on cuisine, substrate and audience. The hue tolerances are implementation parameters.",
        )


class ColorSample(Measurement):
    food: Lab
    vessel: Lab
    table: Lab
    adjacent: Lab | None = None
    palette: Palette | None = None

    def calculate(self) -> dict[str, object]:
        food_gap = abs(lrv(self.food[0]) - lrv(self.vessel[0]))
        table_gap = abs(lrv(self.vessel[0]) - lrv(self.table[0]))
        adjacent = de00(self.food, self.adjacent) if self.adjacent else None
        distance = de00(self.food, self.vessel)
        chroma, hue = polar(*self.food[1:])
        return dict(
            palette=self.palette.calculate() if self.palette else None,
            food_lrv=lrv(self.food[0]),
            chroma=chroma,
            hue_deg=hue,
            de76=dist(self.food, self.vessel),
            food_to_plate_de00=distance,
            adjacent_de00=adjacent,
            adjacent_pass=None if adjacent is None else adjacent >= 15,
            food_to_plate_delta_lrv=food_gap,
            table_to_plate_delta_lrv=table_gap,
            standard_contrast=distance >= 20,
            clinical_contrast=min(food_gap, table_gap) >= 30,
            ref_ids=["REF-P17", "REF-P19"],
        )
