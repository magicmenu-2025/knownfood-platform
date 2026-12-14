"""Versioned KnownFood implementation policy. Authority lenses identify background references."""

import json
from functools import cache
from importlib.resources import files
from typing import Any

from packages.core.models.base import JSONDict

POLICY_SOURCE = "https://api.knowing.food/v1/specs/KHB-0004"


@cache
def corpus() -> JSONDict:
    data: JSONDict = json.loads(
        files("packages.core.diets").joinpath("seed_data/protocols.json").read_bytes()
    )
    return data


def section(rule: JSONDict) -> str:
    return str(
        rule.get("section")
        or {
            "GLP1": "3.2–3.5",
            "MTM": "4.1",
            "IDDSI": "5.4",
            "DRUG": "5.5",
            "LIFESTAGE": "5.6",
            "PERFORMANCE": "5.6",
            "LIFESTYLE": "5.6",
            "RELIGIOUS": "5.6",
        }.get(rule["category"], "5.1–5.5")
    )


def citation(rule: JSONDict) -> str:
    return f"Knowing Food DIET/V2 (2026-12-14), §{section(rule)}, {rule['code']}"


def unit(key: str) -> str:
    if key == "ketogenic_ratio":
        return "g/g"
    if "pct" in key:
        return "%"
    for suffix, value in (
        ("_per_kg_ffm", "kcal/kg"),
        ("_per_kcal", "mL/kcal"),
        ("_per_g", "kcal/g"),
        ("_ug_dfe", "ug DFE"),
        ("_ppm", "ppm"),
        ("_iu", "IU"),
        ("_kcal", "kcal"),
        ("_ml", "mL"),
        ("_mg", "mg"),
        ("_ug", "ug"),
        ("_g", "g"),
    ):
        if key.endswith(suffix):
            return value
    raise ValueError(f"Missing unit for {key}")


def all_bounds(rule: JSONDict) -> list[dict[str, Any]]:
    bounds = [dict(row, profile=rule["authority"]) for row in rule["bounds"]]
    # Keep clinical protocol constraints across lenses. Add the selected population guidance.
    if rule["category"] in {"CLINICAL", "GLP1", "MTM"}:
        for profile, guidance in corpus()["divergence"].items():
            for key in ("sat_fat_pct_kcal", "sodium_mg"):
                bounds.append(
                    dict(
                        key=key,
                        scope="PER_DAY",
                        min=None,
                        max=guidance[key],
                        exclusive=True,
                        profile=profile,
                        lens=True,
                    )
                )
    return bounds
