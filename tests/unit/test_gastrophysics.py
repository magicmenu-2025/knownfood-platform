import base64
import json
import re
from asyncio import run
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageDraw
from pydantic import ValidationError

from packages.core.gastrophysics.camera import Camera, frame, srgb_lab
from packages.core.gastrophysics.colorimetry import ColorSample, de00, lrv
from packages.core.gastrophysics.geometry import Geometry
from packages.core.gastrophysics.pairing_engine import (
    Component,
    Compose,
    Pairing,
    audit_pairing,
    beverage,
    compose,
)
from packages.core.gastrophysics.plating_engine import (
    Bedside,
    Observation,
    Plan,
    Telemetry,
    audit,
    semantic_triage,
    specify,
)
from packages.core.gastrophysics.registry import CATALOG, RULES
from packages.core.gastrophysics.rheology import Rheology
from packages.core.gastrophysics.rubric import Rubric
from packages.core.gastrophysics.thermodynamics import Thermal
from services.api.routers.plating import LightSimulation, MatrixSimulation


def food(slot=1, *, lab=(82, 0, 12), physical=None, sensory=None):
    return Component.model_validate(
        dict(
            slot=slot,
            component_id="c" + str(slot),
            name="sample",
            mass_g=100,
            sensory_vector={"acidity_ph": 5.6, **(sensory or {})},
            physical_profile=dict(
                cie_lab=lab, aw=0.85, texture_tier="T3", morphology="dome", temp_c=65
            )
            | (physical or {}),
        )
    )


def clinical():
    return Plan.model_validate(
        dict(
            mode="clinical_iddsi",
            iddsi_level=4,
            components=[
                food(),
                food(
                    3,
                    lab=(76, 32, 48),
                    physical={"morphology": "rosette"},
                    sensory={"acidity_ph": 3.8},
                ),
            ],
            table_cie_lab=(90, 0, 0),
            footprint_cm2=250,
            ambient_lighting_profile=dict(cct_k=3000, cri=96, r9=85, glare=False),
            vessel_inventory=[
                dict(sku="white", cie_lab=[94, 0, 1], diameter_cm=25.4, rim_cm=2),
                dict(sku="blue", cie_lab=[26, 8, -40], diameter_cm=25.4, rim_cm=2),
            ],
        )
    )


def observation(plan):
    bedside = Bedside(
        fork_drip=True,
        fork_pressure=True,
        spoon_tilt=True,
        tilt_45=True,
        syneresis=False,
        foam=False,
        rigid_gel=False,
        solid_garnish=False,
        particle_mm=0,
    )
    return Observation(
        ir_pass_temp_c=65,
        bedside={c.component_id: bedside.model_copy() for c in plan.components},
        telemetry=Telemetry(
            calibrated=True,
            clinical_delta_lrv=40,
            ellipse_fit=1,
            well_fill_pct=68,
            rim_delta_e=[0],
            height_to_width_ratio=0.4,
            visual_com_offset_pct=10,
            specular_skewness=0.7,
            contour_aligned=True,
            free_liquid_halo=False,
            grease_pool=False,
            pigment_area_pct=(70, 20, 10),
        ),
    )


def test_colour_matrix():
    assert de00((50, 2.6772, -79.7751), (50, 0, -82.7485)) == pytest.approx(2.0425, abs=0.0001)
    assert lrv(0) == 0 and lrv(100) == 100 and lrv(8) == pytest.approx(0.88565, abs=0.0001)
    for pigment, row in zip(CATALOG["pigments"], CATALOG["tables"]["4.1"]["rows"], strict=True):
        for vessel, cell in zip(CATALOG["vessels"], row["cells"][2:7], strict=True):
            sample = ColorSample(
                food=pigment["cie_lab"],
                vessel=vessel["cie_lab"],
                table=[94, 0, 0],
                adjacent=[10, 0, 0],
            ).calculate()
            de, delta = map(float, re.findall(r"= ([\d.]+)", cell))
            assert sample["food_to_plate_de00"] == pytest.approx(de, abs=0.3)
            assert sample["food_to_plate_delta_lrv"] == pytest.approx(delta, abs=0.3)
    assert len(MatrixSimulation(kind="matrix", table=[90, 0, 0]).calculate()["rows"]) == 45
    assert LightSimulation(
        kind="lighting", cri=95, r9=80, cct_k=3100, glare=False, fine_dining=True
    ).calculate()["qualified"]
    assert not ColorSample(
        food=[82, -0.5, 12], vessel=[26, 8, -40], table=[24, 8, -35]
    ).calculate()["clinical_contrast"]


@pytest.mark.parametrize(
    "material,shape,cold,warm,c3,w3,c5,w5",
    [
        ("porcelain", "compact", 300.5, 387, 61.6, 63.6, 57.2, 59.8),
        ("porcelain", "fanned", 131, 191.5, 53.6, 57.8, 46.9, 51.7),
        ("porcelain", "swoosh", 41, 81, 36.5, 48, 30.3, 41.2),
        ("porcelain", "dome", 235.5, 320.5, 59.7, 62.4, 54.6, 57.9),
        ("stoneware", "compact", 305.5, 392.5, 61.7, 63.7, 57.4, 59.9),
        ("slate", "fanned", 130.5, 191.0, 53.6, 57.8, 46.9, 51.7),
        ("melamine", "dome", 256.5, 316.5, 60.4, 62.3, 55.5, 57.8),
    ],
)
def test_thermal_reference(material, shape, cold, warm, c3, w3, c5, w5):
    for t, t_cross, t3, t5 in [(21, cold, c3, c5), (55, warm, w3, w5)]:
        r = Thermal(material=material, shape=shape, vessel_temp_c=t).calculate()
        assert r["time_to_57_2c_sec"] == t_cross
        assert r["temp_at_3min_c"] == pytest.approx(t3, abs=0.11)
        assert r["temp_at_5min_c"] == pytest.approx(t5, abs=0.11)
        if material == "porcelain":
            assert r["interface_temp_c"] == pytest.approx(40.5 if t == 21 else 61.0, abs=0.1)


@pytest.mark.parametrize(
    "material,e", [("porcelain", 1944), ("slate", 2017), ("oak", 450), ("cast_iron", 13249)]
)
def test_effusivity(material, e):
    r = Thermal(material=material, food_temp_c=40).calculate()
    assert r["effusivity"] == pytest.approx(e, abs=1)
    assert r["time_to_57_2c_sec"] == 0


@pytest.mark.parametrize(
    "params,op",
    [
        ({"yield_stress_pa": 4.99}, "PO-12"),
        ({"yield_stress_pa": 18, "finish": "swoosh"}, "PO-05"),
        ({"yield_stress_pa": 21, "finish": "swoosh", "transit_sec": 91}, "PO-04"),
        ({"yield_stress_pa": 20, "finish": "dots"}, "PO-13"),
        ({"yield_stress_pa": 0, "finish": "oil"}, "PO-14"),
        ({"yield_stress_pa": 20, "finish": "dam"}, "PO-06"),
        ({"yield_stress_pa": 1, "adjacent_crisp_aw": 0.59}, "PO-15"),
        ({"yield_stress_pa": 80, "mode": "clinical_iddsi", "iddsi_level": 4}, "PO-24"),
        ({"yield_stress_pa": 35, "mode": "clinical_iddsi", "iddsi_level": 5}, "PO-25"),
        (
            {"yield_stress_pa": 100, "finish": "foam", "mode": "clinical_iddsi", "iddsi_level": 4},
            None,
        ),
        (
            {
                "yield_stress_pa": 100,
                "finish": "rigid_gel",
                "mode": "clinical_iddsi",
                "iddsi_level": 4,
            },
            None,
        ),
    ],
)
def test_rheology(params, op):
    r = Rheology(**params, viscosity_50=4, flow_index_n=0.4).calculate()
    assert r["operation"] == op and r["shear_stress_pa"] == pytest.approx(200)


def test_geometry():
    for row in CATALOG["tables"]["4.2"]["rows"]:
        cells = row["cells"]
        r = Geometry(
            diameter_cm=float(cells[1].split("/")[0]), rim_cm=float(cells[2]), footprint_cm2=200
        ).calculate()
        assert r["delboeuf_ratio"] == pytest.approx(float(cells[8]), abs=0.01)
    with pytest.raises(ValueError):
        Geometry(diameter_cm=10, rim_cm=6, footprint_cm2=100).calculate()
    with pytest.raises(ValueError):
        Rheology(yield_stress_pa=100, viscosity_50=0.1, flow_index_n=0.5).calculate()


@pytest.mark.parametrize(
    "code,x,y,v,w",
    [
        (1, {"marine_pufa": True}, {"iron_mg_per_l": 1.5}, {}, {}),
        (2, {}, {}, {}, {"tannin_astringency": 1}),
        (3, {"traits": ["delicate"]}, {"traits": ["allium"]}, {}, {}),
        (4, {"traits": ["chlorophyll"]}, {}, {}, {"acidity_ph": 4.4}),
        (5, {"traits": ["unstabilized_dairy"]}, {}, {}, {"acidity_ph": 4.5}),
        (6, {"traits": ["wet_pigment"]}, {"traits": ["pale"]}, {}, {}),
        (7, {"aw": 0.59}, {"aw": 0.94}, {}, {}),
        (8, {"traits": ["cold_fragile"]}, {"temp_c": 65}, {}, {}),
        (9, {}, {}, {}, {}),
        (10, {}, {}, {}, {}),
        (11, {}, {}, {"lipid_load_pct": 21}, {"lipid_load_pct": 21}),
        (
            12,
            {"traits": ["bold_sauce"], "aroma_family": "mint"},
            {"traits": ["bold_sauce"], "aroma_family": "chili"},
            {},
            {},
        ),
    ],
)
def test_attribution(code, x, y, v, w):
    plate = Pairing(
        mode="home",
        components=[food(physical=x, sensory=v), food(2, physical=y, sensory=w), food(3)],
    )
    report = audit_pairing(plate)
    hit = next(r for r in report["anti_pairing_violations"] if r["id"] == f"AP-{code:02}")
    assert {"c1", "c2"} <= set(hit["component_ids"]) and hit["ref_ids"] and hit["recovery"]
    if code in [4, 5, 6, 7, 8, 12]:
        plate.contacts = []
        assert hit["id"] not in [v["id"] for v in audit_pairing(plate)["anti_pairing_violations"]]


def test_grammar_constraints_and_beverages():
    meal = [food(physical={"marine_pufa": True}, sensory={"chemesthesis_shu": 2000}), food(2)]
    for c in meal:
        c.compounds = {"herbal"}
    plate = Pairing(mode="home", components=meal)
    assert audit_pairing(plate)["six_law_balance_vector"]["LAW-01"]
    plate.cuisine_grammar = "indian"
    assert not audit_pairing(plate)["six_law_balance_vector"]["LAW-01"]
    matches = beverage(meal, True)["styles"]
    assert all("BEV-04" in s["failed"] for s in matches if not s["zero_proof"])
    assert "BEV-05" in matches[0]["failed"] and any(
        s["matched"] and s["zero_proof"] for s in matches
    )
    result = compose(
        Compose(
            mode="home",
            primary_anchor=meal[0],
            dietary_constraints={"allergens_excluded": ["wheat"]},
        )
    )
    assert result["dietary_holds"] and not result["recommended_plate_slots"]
    assert (
        len(compose(Compose(mode="home", primary_anchor=meal[0]))["recommended_plate_slots"]) == 4
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("fork_drip", False),
        ("fork_pressure", False),
        ("spoon_tilt", False),
        ("tilt_45", False),
        ("syneresis", True),
        ("rigid_gel", True),
        ("foam", True),
        ("solid_garnish", True),
        ("particle_mm", 4.01),
        ("syneresis", None),
    ],
)
def test_clinical_observations(field, value):
    p = clinical()
    p.iddsi_level = 5
    o = observation(p)
    setattr(o.bedside["c1"], field, value)
    r = audit(p, o)
    assert (r["score"], r["status"], r["pass_release_authorized"]) == (
        0,
        "CLINICAL_HARD_BLOCK",
        False,
    )
    assert r["knc_nonconformance"]["findings"]


def test_clinical_plans_and_incomplete_evidence():
    p = clinical()
    o = observation(p)
    assert specify(p)["selected_vessel"]["sku"] == "blue"
    assert audit(p, o)["pass_release_authorized"]
    assert not audit(p, Observation()).get("pass_release_authorized")
    o.telemetry.free_liquid_halo = True
    assert audit(p, o)["status"] == "CLINICAL_HARD_BLOCK"
    p.components[0].physical_profile.traits = {"foam"}
    assert specify(p)["status"] == "CLINICAL_HARD_BLOCK"
    p.components[0].physical_profile.traits = set()
    p.table_cie_lab = (26, 8, -40)
    assert specify(p)["status"] == "HOLD_AT_PASS"
    with pytest.raises(ValidationError):
        Bedside(fork_drip="yes")


def test_calibrated_camera_and_optional_hook():
    def encode(im):
        out = BytesIO()
        im.save(out, format="PNG")
        return base64.b64encode(out.getvalue()).decode()

    mask = Image.new("L", (64, 64))
    draw = ImageDraw.Draw(mask)
    draw.ellipse((2, 2, 61, 61), fill=2)
    draw.ellipse((6, 6, 57, 57), fill=1)
    draw.ellipse((13, 13, 50, 50), fill=3)
    image = Image.new("RGB", mask.size, "white")
    camera = Camera(
        image_base64=encode(image),
        mask_base64=encode(mask),
        clean_rim_lab=srgb_lab((255, 255, 255)),
        calibrated_srgb=True,
        height_to_width_ratio=0.4,
        contour_aligned=True,
        free_liquid_halo=False,
        grease_pool=False,
    )
    reading = Telemetry.model_validate(camera.measure())
    assert reading.ellipse_fit > 0.95 and max(reading.rim_delta_e) == 0
    p = clinical()
    o = observation(p)
    o.camera_calibration = camera
    assert audit(p, o)["cv_extracted_telemetry"]["well_fill_pct"] == reading.well_fill_pct
    o.telemetry.free_liquid_halo = True
    assert audit(p, o)["status"] == "CLINICAL_HARD_BLOCK"
    image.putpixel((31, 3), (60, 30, 30))
    camera.image_base64 = encode(image)
    assert len([x for x in camera.measure()["rim_delta_e"] if x > 4]) == 1
    with pytest.raises(ValueError):
        frame("invalid", "RGB")
    assert run(semantic_triage("station:1")) is None

    async def failure(uri):
        raise TimeoutError()

    assert run(semantic_triage("station:1", failure)) is None


def test_pedigree_and_regression_vectors():
    root = Path(__file__).resolve().parents[2]
    assets = root / "apps/web/public/specifications/stack2/specs"
    valid = {r["ref_id"] for r in CATALOG["references"]}
    assert valid == {f"REF-P{i:02}" for i in range(1, 40)} and len(CATALOG["myths"]) == 15
    assert len(RULES) == 24
    for collection in [
        CATALOG["pigments"],
        CATALOG["vessels"],
        CATALOG["vessel_profiles"],
        CATALOG["thermal_grid"],
        list(CATALOG["thermal_coefficients"].values()),
        CATALOG["operations"],
        CATALOG["rules"],
        CATALOG["myths"],
        *(t["rows"] for t in CATALOG["tables"].values()),
    ]:
        for row in collection:
            assert row["ref_ids"] and set(row["ref_ids"]) <= valid and row["replication_caveat"]
            assert all(row.get(k) for k in ("basis", "evidence_tier", "pedigree_basis"))
    for op in CATALOG["operations"]:
        doc = json.loads((assets / "KPS" / (op["id"] + ".json")).read_text())
        md = (assets / "KPS" / (op["id"] + ".md")).read_text()
        assert len(re.findall(r"^## \d+\.", md, re.M)) == 13 and doc["data"]["op_id"] == op["op_id"]
    for m in CATALOG["myths"]:
        for spec in m["linked_spec_ids"]:
            doc = json.loads((assets / spec.split("-")[0] / (spec + ".json")).read_text())
            assert m["myth_id"] in doc["related_myth_ids"]
        for ref in m["ref_ids"]:
            assert (
                m["myth_id"]
                in next(r for r in CATALOG["references"] if r["ref_id"] == ref)["applied_in"]
            )
    for case, (before, after) in zip(
        CATALOG["cases"], [(33, 93), (32, 94), (36, 91), (44, 98), (27, 94)], strict=True
    ):
        r = Rubric.model_validate(case["baseline_vector"])
        assert r.total() == before and r.total(case["baseline_blocked"]) == (
            0 if before == 27 else before
        )
        assert Rubric.model_validate(case["engineered_vector"]).total() == after


def test_measured_palette_and_framing():
    from packages.core.gastrophysics.colorimetry import Palette

    with pytest.raises(ValidationError, match="area"):
        Palette(colors=[(50, 0, 0), (50, 0, 0)], area_pct=[50, 40])
    pal = Palette(
        colors=[(90, 0, 0), (50, 0, 0), (20, 0, 0)], area_pct=[70, 20, 10], gloss_varies=True
    )
    assert pal.calculate()["monochrome_supported"] and pal.calculate()["goshiki_area_pass"]
    square = Palette(
        colors=[(60, 30, 0), (60, 0, 30), (60, -30, 0), (60, 0, -30)], area_pct=[25] * 4
    )
    assert square.calculate()["quadratic_clash"]
    rim = Geometry(
        diameter_cm=28, rim_cm=3, footprint_cm2=200, wide_rim=True, colored_rim=True
    ).calculate()["framing_study"]
    assert (rim["wide_rim_area_change_pct"], rim["colored_rim_area_change_pct"]) == (10, 3)


def test_pairing_inputs_and_competing_beverage_laws():
    base = dict(mode="home", components=[food(), food(2)])
    for invalid in (
        dict(components=[food(), food()]),
        dict(contacts=[("c1", "missing")]),
        dict(dietary_constraints={"iddsi_level": 4}),
    ):
        with pytest.raises(ValidationError):
            Pairing.model_validate(base | invalid)
    limited = Pairing.model_validate(base | dict(dietary_constraints={"max_sodium_mg_per_svg": 20}))
    assert audit_pairing(limited)["dietary_holds"]
    for req in (
        Compose(mode="home", primary_anchor=food(2)),
        Compose(mode="home", primary_anchor=food(), candidates=[food(2)]),
    ):
        with pytest.raises(ValueError):
            compose(req)
    clash = beverage(
        [food(sensory={"acidity_ph": 2.8, "sweetness_brix": 20, "umami_index": 0.9})], True
    )
    assert {"BEV-01", "BEV-03", "BEV-05"} <= set(
        next(s for s in clash["styles"] if s["style"] == "Low-iron red")["failed"]
    )


def test_station_inputs_and_release_boundaries():
    p = clinical()
    for changed in (
        dict(mode="home"),
        dict(dietary_constraints={"iddsi_level": 5}),
        dict(vessel_inventory=[p.vessel_inventory[0]] * 2),
    ):
        with pytest.raises(ValidationError):
            Plan.model_validate(p.model_dump() | changed)
    p.iddsi_level = None
    assert specify(p)["status"] == "CLINICAL_HARD_BLOCK"
    p = clinical()
    p.components[0].physical_profile.particle_mm = 0.1
    assert specify(p)["status"] == "CLINICAL_HARD_BLOCK"
    p = clinical()
    p.vessel_inventory[1].finish = "glossy"
    assert "Glare-prone finish" in specify(p)["rejected_vessels"][1]["reasons"]
    p = clinical()
    p.finishing_operations = ["PO-18"]
    assert specify(p)["status"] == "CLINICAL_HARD_BLOCK"
    p = clinical()
    o = observation(p)
    with pytest.raises(ValidationError):
        Telemetry.model_validate(o.telemetry.model_dump() | dict(pigment_area_pct=[10, 20, 30]))
    o.telemetry.clinical_delta_lrv = None
    assert audit(p, o)["status"] == "HOLD_AT_PASS"
    o.telemetry.clinical_delta_lrv = 29.99
    assert not audit(p, o)["pass_release_authorized"]
    p.service_temperature = "cold"
    o.ir_pass_temp_c = 6.9
    o.telemetry.clinical_delta_lrv = 35
    assert audit(p, o)["status"] == "PASS_CLINICAL_READY"
    o.ir_pass_temp_c = 7.1
    assert audit(p, o)["status"] == "HOLD_AT_PASS"
    p = clinical()
    p.mode = "home"
    p.iddsi_level = None
    p.template = "clinical"
    with pytest.raises(ValueError, match="Clinical layout"):
        specify(p)
    p.template = "asymmetric"
    p.footprint_cm2 = 50
    assert all(
        "Well fill outside service band" in row["reasons"] for row in specify(p)["rejected_vessels"]
    )
    p.vessel_inventory[0].cie_lab = p.components[0].physical_profile.cie_lab
    assert any(
        "Food-to-plate CIEDE2000 below 20" in row["reasons"]
        for row in specify(p)["rejected_vessels"]
    )
    assert audit(p, Observation())["status"] == "HOLD_AT_PASS"


def test_camera_mask_defects_and_ellipse_validity():
    from packages.core.gastrophysics.camera import ellipse_radius, fit_plate, smudges

    with pytest.raises(ValueError, match="Degenerate"):
        fit_plate(bytes(64), 8, 8)
    with pytest.raises(ValueError, match="fit an ellipse"):
        ellipse_radius(64, 64, 1, 2, -1, 0, 0)
    with pytest.raises(ValueError, match="scale"):
        ellipse_radius(64, 64, -1, 0, -1, 0, 0)
    assert sorted(smudges({(1, 1): 5, (1, 2): 10, (5, 5): 6})) == [6, 10]
    with pytest.raises(ValueError, match="fragmented"):
        smudges({(2 * i, 0): 5 for i in range(4097)})

    def encoded(mode, size, fill=0):
        blob = BytesIO()
        Image.new(mode, size, fill).save(blob, format="PNG")
        return base64.b64encode(blob.getvalue()).decode()

    for image, mode in ((encoded("L", (6, 8)), "L"), (encoded("RGB", (8, 8)), "L")):
        with pytest.raises(ValueError):
            frame(image, mode)
    cam = Camera(
        mask_base64=encoded("L", (12, 12)),
        clean_rim_lab=(100, 0, 0),
        calibrated_srgb=True,
        height_to_width_ratio=0.4,
        contour_aligned=True,
        free_liquid_halo=False,
        grease_pool=False,
    )
    for image in (None, encoded("RGB", (8, 8)), encoded("RGB", (12, 12))):
        cam.image_base64 = image
        with pytest.raises(ValueError):
            cam.measure()


def test_complete_reference_index_and_published_downloads():
    root = Path(__file__).resolve().parents[2]
    app = root / "apps/web"
    directory = app / "public/specifications/stack2/specs"
    edition = json.loads((app / "public/gastrophysics/edition.json").read_bytes())
    reverse = edition["reverse_traceability"]
    ids = (
        ["KHB-0004", "KSP-0008", "KSP-0009", "KKQ-5101", "KKQ-5102"]
        + [f"KPS-{3300 + i}" for i in range(1, 26)]
        + [f"KTM-{5200 + i}" for i in range(1, 7)]
    )
    assert len(ids) == len(set(ids)) == 36
    for id_ in ids:
        stem = directory / id_.split("-")[0] / id_
        document = json.loads(stem.with_suffix(".json").read_bytes())
        assert stem.with_suffix(".md").stat().st_size and document["ref_ids"]
        assert all(id_ in reverse[ref] for ref in document["ref_ids"])
    for reference in CATALOG["references"]:
        assert reference["applied_in"] == reverse[reference["ref_id"]] and reference[
            "primary_url_or_doi"
        ].startswith("https://")
    for myth in CATALOG["myths"]:
        for route in myth["linked_routes"]:
            assert list((app / "src/app").glob("*/" + route.strip("/") + "/page.tsx"))
