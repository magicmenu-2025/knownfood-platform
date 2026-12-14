"""Plating plans are distinct from observations of an actual serving."""

from collections.abc import Awaitable, Callable
from itertools import combinations
from typing import Annotated, Any, Literal

from pydantic import Field, StrictBool, model_validator

from .camera import Camera
from .colorimetry import Lab, Measurement, de00, lrv
from .geometry import Geometry, Template
from .pairing_engine import Pairing, audit_pairing
from .registry import OPS
from .rubric import Rubric
from .state import PlatingState
from .thermodynamics import Material, Shape, Thermal


class Vessel(Measurement):
    sku: str = Field(min_length=1, max_length=80)
    cie_lab: Lab
    diameter_cm: float = Field(gt=0, le=100)
    rim_cm: float = Field(ge=0, le=50)
    material: Material = "porcelain"
    finish: Literal["matte", "satin", "glossy"] = "matte"
    temp_c: float = Field(default=55, ge=-10, le=180)


class Lighting(Measurement):
    cct_k: float = Field(ge=1000, le=20000)
    cri: float = Field(ge=0, le=100)
    r9: float = Field(ge=-100, le=100)
    glare: StrictBool

    def passes(self, fine: bool) -> bool:
        return (
            2700 <= self.cct_k <= 3500
            and self.cri >= (95 if fine else 90)
            and self.r9 >= (80 if fine else 50)
            and not self.glare
        )


class Plan(Pairing):
    vessel_inventory: list[Vessel] = Field(min_length=1, max_length=40)
    table_cie_lab: Lab
    footprint_cm2: float = Field(gt=0, le=5000)
    template: Template = "asymmetric"
    steam_table: bool = False
    transit_sec: float = Field(default=0, ge=0, le=3600)
    finishing_operations: list[Annotated[str, Field(pattern=r"^PO-(?:0[4-9]|1[0-9])$")]] = Field(
        default_factory=list, max_length=16
    )
    service_temperature: Literal["hot", "cold"] = "hot"
    shape: Shape = "compact"
    ambient_lighting_profile: Lighting
    memory_care_contrast_mode: bool = False
    iddsi_level: Literal[4, 5] | None = None

    @model_validator(mode="after")
    def validate_plan(self) -> "Plan":
        if self.iddsi_level and self.mode != "clinical_iddsi":
            raise ValueError("IDDSI level requires clinical mode")
        if self.iddsi_level and self.dietary_constraints.iddsi_level not in (
            None,
            self.iddsi_level,
        ):
            raise ValueError("Conflicting IDDSI levels")
        if len({v.sku for v in self.vessel_inventory}) != len(self.vessel_inventory):
            raise ValueError("Duplicate vessel SKU")
        return self


class Bedside(Measurement):
    fork_drip: StrictBool | None = None
    fork_pressure: StrictBool | None = None
    spoon_tilt: StrictBool | None = None
    tilt_45: StrictBool | None = None
    syneresis: StrictBool | None = None
    rigid_gel: StrictBool | None = None
    foam: StrictBool | None = None
    solid_garnish: StrictBool | None = None
    particle_mm: float | None = Field(default=None, ge=0, le=100)


class Telemetry(Measurement):
    clinical_delta_lrv: float | None = Field(default=None, ge=0, le=100)
    food_to_plate_de00: float | None = Field(default=None, ge=0)
    min_adjacent_de00: float | None = Field(default=None, ge=0)
    calibrated: StrictBool
    ellipse_fit: Annotated[float, Field(gt=0, le=1)]
    well_fill_pct: Annotated[float, Field(ge=0, le=100)]
    rim_delta_e: list[Annotated[float, Field(ge=0, le=200)]] = Field(max_length=4096, min_length=1)
    height_to_width_ratio: float = Field(ge=0, le=5)
    visual_com_offset_pct: float = Field(ge=0, le=100)
    specular_skewness: float
    contour_aligned: StrictBool
    free_liquid_halo: StrictBool
    grease_pool: StrictBool
    pigment_area_pct: tuple[float, float, float]

    @model_validator(mode="after")
    def areas(self) -> "Telemetry":
        if min(self.pigment_area_pct) < 0 or abs(sum(self.pigment_area_pct) - 100) > 0.1:
            raise ValueError("Pigment area fractions must total 100 percent")
        return self


class Observation(Measurement):
    ir_pass_temp_c: float | None = Field(default=None, ge=-20, le=150)
    telemetry: Telemetry | None = None
    bedside: dict[str, Bedside] = Field(default_factory=dict, max_length=12)
    camera_calibration: Camera | None = None
    overhead_image_uri: str | None = Field(default=None, max_length=500)


def hazards(
    plan: Pairing, bedside: dict[str, Bedside], level: int | None, observed: bool
) -> list[str]:
    reasons: list[str] = []
    if plan.mode != "clinical_iddsi":
        return reasons
    if level not in (4, 5):
        reasons.append("Missing adult IDDSI level")
    for c in plan.components:
        p = c.physical_profile
        risks = p.traits & {"foam", "rigid_gel", "syneresis", "solid_garnish"}
        if p.texture_tier in ("T1", "T2", "T5") or risks:
            reasons.append(c.component_id + ": hazardous texture or garnish")
        if p.particle_mm is not None and p.particle_mm > (4 if level == 5 else 0):
            reasons.append(c.component_id + ": particle size")
        if not observed:
            continue
        b = bedside.get(c.component_id)
        if not b:
            reasons.append(c.component_id + ": missing bedside observations")
            continue
        for gate in ("fork_drip", "fork_pressure", "spoon_tilt", "tilt_45"):
            if getattr(b, gate) is not True:
                reasons.append(c.component_id + ": " + gate)
        for hazard in ("syneresis", "rigid_gel", "foam", "solid_garnish"):
            if getattr(b, hazard) is not False:
                reasons.append(c.component_id + ": " + hazard)
        if b.particle_mm is None or b.particle_mm > (4 if level == 5 else 0):
            reasons.append(c.component_id + ": particle size")
    return reasons


def block(reasons: list[str]) -> dict[str, Any]:
    return dict(
        status="CLINICAL_HARD_BLOCK",
        provenance=dict(ref_ids=["REF-P18"], related_myth_ids=["MYTH-P13"]),
        audit_status="CLINICAL_HARD_BLOCK",
        score=0,
        pass_release_authorized=False,
        knc_nonconformance=dict(
            type="KNC",
            spec_id="KTM-5204",
            severity="critical",
            findings=reasons,
            ref_ids=["REF-P18"],
        ),
        recovery_protocol="Hold the serving. Correct the affected batch and repeat the physical tests at service temperature.",
    )


def specify(plan: Plan) -> dict[str, Any]:
    clinical = plan.mode == "clinical_iddsi"
    level = plan.iddsi_level or plan.dietary_constraints.iddsi_level
    reasons = hazards(plan, {}, level, False)
    if reasons:
        return block(reasons)
    template = "clinical" if clinical else plan.template
    if not clinical and template == "clinical":
        raise ValueError("Clinical layout requires clinical mode")
    tier = "clinical_iddsi" if clinical else plan.service_tier
    eligible = []
    rejected = []
    colors = [c.physical_profile.cie_lab for c in plan.components]
    for v in plan.vessel_inventory:
        geom = Geometry(
            diameter_cm=v.diameter_cm,
            rim_cm=v.rim_cm,
            footprint_cm2=plan.footprint_cm2,
            service_tier=tier,
            template=template,
        ).calculate()
        distance = min(de00(lab, v.cie_lab) for lab in colors)
        gap = min(abs(lrv(v.cie_lab[0]) - lrv(lab[0])) for lab in colors)
        table_gap = abs(lrv(v.cie_lab[0]) - lrv(plan.table_cie_lab[0]))
        failures = []
        if clinical or plan.memory_care_contrast_mode:
            if min(gap, table_gap) < 30:
                failures.append("Dual LRV separation below 30")
            if v.finish == "glossy":
                failures.append("Glare-prone finish")
        elif distance < 20:
            failures.append("Food-to-plate CIEDE2000 below 20")
        if not geom["fill_pass"]:
            failures.append("Well fill outside service band")
        if failures:
            rejected.append(dict(sku=v.sku, reasons=failures))
        else:
            eligible.append((distance, v, geom, gap, table_gap))
    base: dict[str, Any] = dict(
        rejected_vessels=rejected,
        selected_vessel=None,
        terminal_plating_dag=[],
        pass_release_authorized=False,
        provenance=dict(
            ref_ids=["REF-P14", "REF-P17", "REF-P18", "REF-P19", "REF-P23", "REF-P24"],
            related_myth_ids=["MYTH-P02", "MYTH-P11"],
        ),
    )
    if not eligible:
        return base | dict(status="HOLD_AT_PASS")
    distance, v, geom, gap, table_gap = max(eligible, key=lambda row: row[0])
    anchor = next(c for c in plan.components if c.slot == 1)
    thermal = Thermal(
        material=v.material,
        shape=plan.shape,
        vessel_temp_c=v.temp_c,
        food_temp_c=anchor.physical_profile.temp_c,
    ).calculate()
    seq = {
        "asymmetric": [4, 8, 9, 11, 12, 19],
        "diagonal": [5, 8, 9, 13, 17],
        "radial": [7, 10, 11, 14, 17],
        "plinth": [4, 6, 10, 15, 18],
        "clinical": [23, 24 if level == 4 else 25, 16],
    }[template]
    for op_id in plan.finishing_operations:
        if plan.mode not in OPS[op_id]["modes"]:
            return (
                block([op_id + " is ineligible in clinical mode"])
                if clinical
                else base | dict(status="HOLD_AT_PASS")
            )
    steps = list(
        dict.fromkeys(
            [
                1,
                2 if plan.service_temperature == "hot" else 3,
                *([22] if plan.steam_table else []),
                *seq,
                *[int(op[-2:]) for op in plan.finishing_operations],
                20,
                21,
            ]
        )
    )
    dag: list[dict[str, Any]] = []
    for i, n in enumerate(steps):
        op = OPS[f"PO-{n:02}"]
        dag.append(
            dict(
                op_id=op["op_id"],
                spec_id=op["id"],
                action=op["title"],
                gate=op["gates"],
                depends_on=[dag[-1]["op_id"]]
                if i
                else sorted({u for c in plan.components for u in c.upstream_uo_nodes}),
                ref_ids=op["ref_ids"],
            )
        )
    specification = base | dict(
        status="SPECIFIED",
        template=template,
        selected_vessel=v.model_dump(),
        terminal_plating_dag=dag,
        spatial_coordinate_map=geom["spatial_coordinate_map"],
        thermal_survival_window_sec=thermal["time_to_57_2c_sec"]
        if plan.service_temperature == "hot"
        else None,
        visual_audit_checklist=["V1", "V2", "V3", "V4", "V5"],
        plating_state=dict(
            vessel_sku=v.sku,
            vessel_cie_lab=v.cie_lab,
            vessel_lrv=lrv(v.cie_lab[0]),
            vessel_temp_c=v.temp_c,
            well_fill_pct=geom["well_fill_pct"],
            delboeuf_ratio=geom["delboeuf_ratio"],
            min_adjacent_de00=min(de00(a, b) for a, b in combinations(colors, 2)),
            food_to_plate_de00=distance,
            clinical_delta_lrv=min(gap, table_gap),
            height_to_width_ratio=None,
            visual_com_offset_pct=None,
            thermal_survival_sec=thermal["time_to_57_2c_sec"]
            if plan.service_temperature == "hot"
            else None,
            max_yield_stress_pa=max(c.physical_profile.yield_stress_pa for c in plan.components),
            syneresis_detected=None,
            rim_anomalies=None,
        ),
    )

    state = PlatingState.model_validate(specification["plating_state"]).model_dump()
    specification["plating_state"] = state
    dag[-1]["plating_state"] = state
    return specification


def audit(plan: Plan, observation: Observation) -> dict[str, Any]:
    t = observation.telemetry
    if observation.camera_calibration:
        measured = Telemetry.model_validate(observation.camera_calibration.measure())
        # A positive hazard on either channel cannot be cleared by the other.
        if t and t.free_liquid_halo:
            measured.free_liquid_halo = True
        t = measured
    reasons = hazards(
        plan, observation.bedside, plan.iddsi_level or plan.dietary_constraints.iddsi_level, True
    )
    if plan.mode == "clinical_iddsi" and t and t.free_liquid_halo:
        reasons.append("Free liquid halo observed")
    if reasons:
        return block(reasons)
    spec = specify(plan)
    pairing = audit_pairing(plan)
    if (
        not t
        or not t.calibrated
        or t.ellipse_fit < 0.95
        or spec["status"] != "SPECIFIED"
        or observation.ir_pass_temp_c is None
    ):
        return dict(
            status="HOLD_AT_PASS",
            audit_status="HOLD_AT_PASS",
            provenance=spec["provenance"],
            pass_release_authorized=False,
            score=None,
            recovery_protocol="Supply calibrated telemetry, pass temperature and an eligible vessel.",
        )
    state = spec["plating_state"].copy()
    for field in ("clinical_delta_lrv", "food_to_plate_de00", "min_adjacent_de00"):
        value = getattr(t, field)
        if value is not None:
            state[field] = value
    chroma = max(
        abs(a - b)
        for a, b in zip(sorted(t.pigment_area_pct, reverse=True), (70, 20, 10), strict=True)
    )
    from .geometry import BANDS

    low, high = BANDS["clinical_iddsi" if plan.mode == "clinical_iddsi" else plan.service_tier]
    visual = dict(
        V1=4 * int(state["food_to_plate_de00"] >= 20)
        + 4 * int(state["min_adjacent_de00"] >= 15)
        + 4 * int(chroma <= 5),
        V2=10 * int(low <= t.well_fill_pct <= high),
        V3=5 * int(0.35 <= t.height_to_width_ratio <= 0.65)
        + 5 * int(t.visual_com_offset_pct <= 15),
        V4=10
        * int(
            t.specular_skewness > 0
            and t.contour_aligned
            and not (t.grease_pool or t.free_liquid_halo)
        ),
        V5=8 * int(max(t.rim_delta_e) <= 4),
    )
    score = Rubric.model_validate(visual | pairing["pairing_sub_scores"]).total()
    status = (
        "PASS_READY"
        if score >= 85
        else "SERVICEABLE"
        if score >= 70
        else "DEFICIENT"
        if score >= 50
        else "HOLD_AT_PASS"
    )
    if (
        (
            observation.ir_pass_temp_c < 57.2
            if plan.service_temperature == "hot"
            else observation.ir_pass_temp_c > 7
        )
        or (
            (plan.mode == "clinical_iddsi" or plan.memory_care_contrast_mode)
            and (t.clinical_delta_lrv is None or t.clinical_delta_lrv < 30)
        )
        or pairing["dietary_holds"]
        or pairing["anti_pairing_violations"]
        or not pairing["accent_gate_pass"]
        or (
            plan.service_temperature == "hot"
            and plan.transit_sec > 0
            and spec["thermal_survival_window_sec"] is not None
            and plan.transit_sec > spec["thermal_survival_window_sec"]
        )
        or max(t.rim_delta_e) > 4
        or not plan.ambient_lighting_profile.passes(plan.service_tier == "fine_dining")
    ):
        status = "HOLD_AT_PASS"
    if status == "PASS_READY" and plan.mode == "clinical_iddsi":
        status = "PASS_CLINICAL_READY"
    return dict(
        score=score,
        audit_status=status,
        status=status,
        visual_sub_scores=visual,
        visual_score=sum(visual.values()),
        plating_state=PlatingState.model_validate(
            state
            | dict(
                height_to_width_ratio=t.height_to_width_ratio,
                visual_com_offset_pct=t.visual_com_offset_pct,
                syneresis_detected=t.free_liquid_halo,
                well_fill_pct=t.well_fill_pct,
                rim_anomalies=sum(x > 4 for x in t.rim_delta_e),
            )
        ).model_dump(),
        pairing_sub_scores=pairing["pairing_sub_scores"],
        cv_extracted_telemetry=t.model_dump()
        | dict(rim_anomalies=sum(x > 4 for x in t.rim_delta_e)),
        pass_release_authorized=status in ("PASS_READY", "PASS_CLINICAL_READY"),
        recovery_protocol="Correct failed station checks and repeat the pass audit."
        if status not in ("PASS_READY", "PASS_CLINICAL_READY")
        else None,
        knc_nonconformance=None,
        provenance=spec["provenance"],
    )


async def semantic_triage(
    uri: str, hook: Callable[[str], Awaitable[str]] | None = None
) -> str | None:
    if hook is None:
        return None
    try:
        return await hook(uri)
    except (TimeoutError, OSError):
        return None
