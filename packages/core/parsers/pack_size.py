import re
from dataclasses import dataclass
from math import isfinite

from packages.core.enums import PricingUOM
from packages.core.schemas.profiles import (
    Case,
    ConsumerUnit,
    InnerPack,
    PackagingHierarchy,
    Serving,
)

MASS = {"g": 1.0, "kg": 1000.0, "lb": 453.59237, "oz": 28.349523125}
VOLUME = {"ml": 1.0, "l": 1000.0, "fl oz": 29.5735295625, "qt": 946.352946, "ga": 3785.411784}
UNITS = {"gal": "ga", "ct": "ea", "can": "cn", "lbs": "lb", "#": "lb"}


@dataclass(frozen=True)
class PackSize:
    raw: str
    case_count: int | None
    inner_unit_qty: float | None
    inner_unit_uom: str | None
    total_mass_g: float | None
    total_volume_ml: float | None
    is_catch_weight: bool
    pricing_uom: PricingUOM | None
    container_size: str | None = None

    def hierarchy(
        self,
        serving: Serving | None = None,
        servings_per_inner_unit: float | None = None,
        servings_per_case: float | None = None,
    ) -> PackagingHierarchy:
        if servings_per_case is None and servings_per_inner_unit and self.case_count:
            servings_per_case = servings_per_inner_unit * self.case_count
        units = self.inner_unit_qty if self.inner_unit_uom == "ea" else None
        return PackagingHierarchy(
            case=Case(
                inner_packs_per_case=self.case_count,
                inner_pack=InnerPack(
                    consumer_units_per_inner=int(units) if units and units.is_integer() else None,
                    consumer_unit=ConsumerUnit(serving=serving),
                ),
            ),
            pack_string_raw=self.raw or None,
            pricing_uom=self.pricing_uom,
            is_catch_weight=self.is_catch_weight,
            net_weight_lb=self.total_mass_g / MASS["lb"] if self.total_mass_g else None,
            servings_per_inner_unit=servings_per_inner_unit,
            servings_per_case=servings_per_case,
        )


def parse_pack_size(raw: str, pricing_uom: PricingUOM | None = None) -> PackSize:
    value = " ".join(raw.lower().strip().split())
    marker = r"\b(?:avg\.?|cw|catch[ -]weight)(?!\w)"
    catch = bool(re.search(marker, value)) or pricing_uom == PricingUOM.LB
    value = re.sub(marker, "", value).strip(" ()")
    match = re.fullmatch(r"(?:(\d+)\s*/\s*)?(#?)(\d+(?:\.\d+)?)\s*(fl\.?\s*oz\.?|[a-z#]+)", value)
    if not match:
        return PackSize(raw, None, None, None, None, None, catch, pricing_uom)
    count, marker_hash, number, raw_unit = match.groups()
    unit = UNITS.get(raw_unit, raw_unit)
    if raw_unit.startswith("fl"):
        unit = "fl oz"
    n, qty = int(count or 1), float(number)
    if n <= 0 or not isfinite(qty) or qty <= 0 or unit not in {*MASS, *VOLUME, "ea", "cn"}:
        return PackSize(raw, None, None, None, None, None, catch, pricing_uom)
    if marker_hash and unit == "cn":
        return PackSize(raw, n, 1.0, "ea", None, None, catch, pricing_uom, f"#{number} CN")
    if unit in {"fl oz", "l"}:
        qty, unit = qty * VOLUME[unit], "ml"
    elif unit == "kg":
        qty, unit = qty * MASS[unit], "g"
    return PackSize(
        raw,
        n,
        qty,
        unit,
        n * qty * MASS[unit] if unit in MASS else None,
        n * qty * VOLUME[unit] if unit in VOLUME else None,
        catch,
        pricing_uom,
    )
