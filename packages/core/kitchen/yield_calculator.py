"""USDA Cooking Yields Release 2, September 2014. Select by exact NDB and method."""

import csv
from functools import cache
from pathlib import Path

SOURCE = "https://ndownloader.figshare.com/files/43365402"
DATA = Path(__file__).with_name("data")


@cache
def reference_yields() -> dict[tuple[str, str], float]:
    with (DATA / "usda-yields-r2.csv").open(encoding="cp1252", newline="") as f:
        return {
            (r["NDB"], r["Preparation Method1"]): float(r[" Cooking Yield %"]) / 100
            for r in csv.DictReader(f)
            if r["NDB"].strip() and r[" Cooking Yield %"].strip()
        }


def cooked_mass(
    raw_g: float | None,
    *,
    measured_g: float | None,
    factor: float | None,
    ndb: str | None,
    method: str | None,
) -> tuple[float | None, str]:
    if measured_g is not None:
        return measured_g, f"Observed cooked output mass {measured_g} g"
    if ndb is not None or method is not None:
        factor = reference_yields().get((ndb or "", method or ""))
        basis = f"USDA Cooking Yields R2, NDB {ndb}, {method}"
    else:
        basis = "DAG yield factor"
    return (
        raw_g * factor if raw_g is not None and factor is not None else None,
        f"{basis}: {raw_g} g × {factor}",
    )
