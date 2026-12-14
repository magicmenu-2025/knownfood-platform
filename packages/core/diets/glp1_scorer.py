"""DIET/V2 label score. A numeric score is independent of clinical compliance."""

from statistics import fmean
from typing import Literal

from pydantic import Field

from packages.core.schemas.profiles import Amount, Contract

DV = {
    "vitamin_b12_ug": 2.4,
    "vitamin_d_iu": 800.0,
    "calcium_mg": 1300.0,
    "iron_mg": 18.0,
    "potassium_mg": 4700.0,
    "magnesium_mg": 420.0,
    "zinc_mg": 11.0,
    "folate_ug_dfe": 400.0,
}
WEIGHTS = {"PCD": 0.35, "GI": 0.25, "MD": 0.20, "HF": 0.10, "UPF": 0.10}


class ScoreInput(Contract):
    # All absolute nutrient amounts must be measured on the same serving basis.
    kcal: Amount | None = None
    protein_g: Amount | None = None
    fat_g: Amount | None = None
    leucine_g: Amount | None = None
    micronutrients: dict[str, Amount | None] = Field(default_factory=dict)
    energy_density_kcal_per_g: Amount | None = None
    moisture_pct: Amount | None = Field(default=None, le=100)
    total_fiber_g: Amount | None = None
    soluble_fiber_g: Amount | None = None
    insoluble_fiber_g: Amount | None = None
    processing: Literal[
        "MINIMALLY_PROCESSED",
        "PROCESSED_CULINARY",
        "PROCESSED",
        "ULTRA_PROCESSED",
        "INSUFFICIENT_DATA",
    ] = "INSUFFICIENT_DATA"
    upf_marker_present: bool | None = None
    deep_fried: bool = False
    phase: Literal["A", "B", "C", "D"] = "B"
    nausea_or_gerd: bool = False


class ScoreResult(Contract):
    composite_score: float | None
    subscores: dict[str, float | None]
    meets_leucine_mps_threshold: bool | None
    upf_unknown_penalty: bool
    data_completeness_warning: bool
    calculation_trace: list[str]


def score_glp1(food: ScoreInput) -> ScoreResult:
    kcal, protein, fat = food.kcal, food.protein_g, food.fat_g
    trace = []
    pcd = gi = md = hf = None
    if protein is not None and kcal is not None:
        pcd = min(100.0, protein * 1000 / kcal) if kcal else (100.0 if protein else 0.0)
        trace.append(f"PCD({protein} g protein, {kcal} kcal) = {pcd}")
    if fat is not None:
        gi = max(0.0, 100 - 4 * max(0.0, min(fat, 15.0) - 10.0) - 5 * max(0.0, fat - 15.0))
        if food.deep_fried:
            gi = min(15.0, gi)
        if food.nausea_or_gerd and fat > 10:
            gi = 0.0
        trace.append(
            f"GI({fat} g fat, deep_fried={food.deep_fried}, nausea_or_gerd={food.nausea_or_gerd}) = {gi}"
        )
    densities = []
    if kcal:
        for name, dv in DV.items():
            amount = food.micronutrients.get(name)
            if amount is not None:
                pct = 10000 * amount / (dv * kcal)
                densities.append(pct)
                trace.append(f"{name}: 10000 * {amount} / ({dv} * {kcal}) = {pct} %DV/100kcal")
    if densities:
        md = min(50.0 if len(densities) < 2 else 100.0, 10 * fmean(densities))
        trace.append(
            f"MD = 10 * mean({densities}), capped at {50 if len(densities) < 2 else 100} = {md}"
        )
    # KnownFood scoring convention for the qualitatively specified HF component.
    # Half reflects moisture/density, half the soluble fraction of measured fiber.
    density, moisture = food.energy_density_kcal_per_g, food.moisture_pct
    soluble, total = food.soluble_fiber_g, food.total_fiber_g
    hydrated = (density is not None and density <= 1.5) or (moisture is not None and moisture >= 60)
    hydration_known = hydrated or (density is not None and moisture is not None)
    if hydration_known and total is not None and (total == 0 or soluble is not None):
        if soluble is not None and soluble > total:
            raise ValueError("soluble fiber exceeds total fiber")
        fraction = (soluble or 0.0) / total if total else 0.0
        hf = 50.0 * hydrated + 50.0 * fraction
        if food.phase == "A":
            if food.insoluble_fiber_g is None and total > 8:
                hf = None
            elif food.insoluble_fiber_g is not None and food.insoluble_fiber_g > 8:
                hf *= 0.5
        if (
            hf is not None
            and food.phase in ("C", "D")
            and density is not None
            and density <= 1.25
            and fraction
        ):
            hf = min(100.0, hf + 10.0)
        trace.append(
            f"HF = 50*{int(hydrated)} + 50*{fraction}, phase {food.phase}, density {density}, insoluble {food.insoluble_fiber_g} -> {hf}"
        )
    upf_unknown = (
        (food.processing == "INSUFFICIENT_DATA" or food.upf_marker_present is None)
        and food.upf_marker_present is not True
        and food.processing != "ULTRA_PROCESSED"
    )
    upf = (
        0.0
        if upf_unknown or food.upf_marker_present
        else {
            "ULTRA_PROCESSED": 0.0,
            "PROCESSED": 65.0,
            "MINIMALLY_PROCESSED": 100.0,
            "PROCESSED_CULINARY": 100.0,
            "INSUFFICIENT_DATA": 0.0,
        }[food.processing]
    )
    trace.append(f"UPF({food.processing}, markers={food.upf_marker_present}) = {upf}")
    scores = {"PCD": pcd, "GI": gi, "MD": md, "HF": hf, "UPF": upf}
    composite = None
    if all(v is not None for v in scores.values()):
        composite = round(sum(WEIGHTS[k] * v for k, v in scores.items() if v is not None), 2)
        trace.append(" + ".join(f"{WEIGHTS[k]}*{v}" for k, v in scores.items()) + f" = {composite}")
    else:
        trace.append(
            "Missing score component(s): " + ", ".join(k for k, v in scores.items() if v is None)
        )
    return ScoreResult(
        composite_score=composite,
        subscores=scores,
        calculation_trace=trace,
        meets_leucine_mps_threshold=None if food.leucine_g is None else food.leucine_g >= 2.5,
        data_completeness_warning=len(densities) < 2 or composite is None or upf_unknown,
        upf_unknown_penalty=upf_unknown,
    )
