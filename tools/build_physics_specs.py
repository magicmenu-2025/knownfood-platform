"""Build the Stack 2 physics documents and their offline distribution from the monograph."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps/web"
ASSETS = WEB / "public/specifications/stack2"
SOURCE = Path("docs/monographs/culinary-physics-dag-monograph.md")
TEXT = (ROOT / SOURCE).read_text()
SOURCE_HASH = hashlib.sha256((ROOT / SOURCE).read_bytes()).hexdigest()
FAMILIES = {
    "KSP": "Standard Practice",
    "KHB": "Handbook",
    "KPS": "Process Specification",
    "KTM": "Test Method",
}
KPS_HEADINGS = re.findall(r"^## \d+\. (.+)$", (ASSETS / "specs/KPS/KPS-3101.md").read_text(), re.M)
PRECEDENCE = "Law → KSP → KAS → KFS/KPS → KTM/KKQ → KHB. Apply the governing safety limit before optimizing a quality target."
OPERATIONS = re.findall(r"^- \*\*`(UO-\d+)` (.*?):\*\* (.+)$", TEXT, re.M)
CAPABILITIES = [
    "HOLD_COLD",
    "HOLD_COLD",
    "HOLD_COLD",
    "MANUAL_PREP",
    "MANUAL_PREP",
    "INDUCTION",
    "INDUCTION",
    "INDUCTION",
    "INDUCTION",
    "INDUCTION",
    "DRY_HEAT",
    "DRY_HEAT",
    "DRY_HEAT",
    "DRY_HEAT",
    "INDUCTION",
    "HOLD_HOT",
    "STEAM",
    "INDUCTION",
    "INDUCTION",
    "INDUCTION",
    "INDUCTION",
    "MIX",
    "HOLD_HOT",
    "MIX",
    "INDUCTION",
    "MIX",
    "THERMOMETER",
    "MANUAL_PREP",
    "BLEND",
    "MANUAL_PREP",
]
MECHANISMS = (
    ["Diffusion"] * 3
    + ["Protein chemistry", "Geometry"]
    + ["Heat transfer"] * 8
    + ["Moist heat"] * 5
    + ["Extraction", "Evaporation", "Extraction"]
    + ["Emulsification"] * 3
    + [
        "Gelatinization",
        "Protein chemistry",
        "Heat transfer",
        "Seasoning",
        "Shear",
        "Acidification",
    ]
)
REPAIRS = [
    "Divide the load among batches or increase usable pan area.",
    "Dry the surface and select cookware rated for the target temperature.",
    "Add a preheat criterion and a measured or sensory endpoint.",
    "Use a probe endpoint and rest profile, or lower the braising liquid below its local boil.",
    "Bloom minced garlic briefly before adding liquid.",
    "Move acid addition downstream of the tenderness gate.",
    "Temper the dairy off heat or cool the sauce before mounting butter.",
    "Add delicate herbs at service and season mushrooms after browning.",
    "Select a starch and dose compatible with the service regime.",
    "Weigh the salt and season after measuring the reduced mass.",
    "Adjust fat and continuous phase and use a suitable emulsifier.",
    "Retaste at service temperature and introduce the missing contrast.",
    "Release independent preparation activities in parallel.",
    "Vent the crust and add sauce immediately before service.",
    "Remove the hazard and verify the governing process using measured evidence.",
]
METHODS = [
    (
        "Thermal Surface and Core Profiling",
        "Use a calibrated contact probe at the surface and coldest core. Log timestamps, thickness, geometry, sensor placement and calibration. Record the minimum dwell temperature. Keep projected carryover separate from observations.",
        "Core and surface time series in °C, elapsed seconds and instrument uncertainty.",
        "KTM-3001",
    ),
    (
        "TRPM5-Calibrated Closed-Loop Tasting",
        "Weigh a test portion, measure its service temperature, record the observed symptom, dose one lever, mix and taste again at the same temperature. Repeat on an untreated control before scaling.",
        "Baseline, dose in grams, serving temperature and paired sensory observations.",
        "KSP-0007",
    ),
    (
        "Salinity and pH Verification",
        "Homogenize a representative sample, record dilution and sample temperature. Calibrate the pH meter with buffers bracketing the sample. Determine salt using a matrix-appropriate validated chloride method. Keep titratable acidity distinct from pH.",
        "Replicates, calibration, pH, grams NaCl per 100 g and measurement uncertainty.",
        "KSP-0002",
    ),
    (
        "Emulsion Hot-Hold Shear Test",
        "Record initial temperature, droplet size and continuous-phase viscosity. Apply the proposed shear regime and hold at the planned service temperature. Observe separated layer depth and repeat after shear stops.",
        "Time, temperature, shear conditions, observed layer depth and estimated creaming rate.",
        "KHB-0003",
    ),
    (
        "Water Activity and Crust Moisture Test",
        "Calibrate the water activity meter with reference standards bracketing the expected range. Sample crust and interior separately, equilibrate at a reported temperature and repeat after holding.",
        "Sample location, temperature, elapsed time, water activity and crispness assessment.",
        "KSP-0002",
    ),
]
STATE_FIELDS = {
    "mass_g": (0, None),
    "thickness_mm": (0, None),
    "core_temp_c": (-273.15, None),
    "surface_temp_c": (-273.15, None),
    "surface_aw": (0, 1),
    "surface_free_water_g": (0, None),
    "ph": (0, 14),
    "salinity_pct": (0, 100),
    "fat_pct": (0, 100),
    "euc_mg_100g": (0, None),
    "collagen_hydrolysis_pct": (0, 100),
}


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def section(prefix):
    heading = re.search(r"^#{3,4} " + re.escape(prefix) + r".*?\n", TEXT, re.M)
    if not heading:
        raise ValueError(prefix)
    return re.split(r"^#{2,4} |^---$", TEXT[heading.end() :], maxsplit=1, flags=re.M)[0].strip()


def table(prefix):
    rows = [
        line.strip("|").split("|") for line in section(prefix).splitlines() if line.startswith("|")
    ]
    headers = [cell.strip() for cell in rows[0]]
    return [
        dict(zip(headers, [c.strip().replace("**", "") for c in row], strict=True))
        for row in rows[2:]
    ]


def requirement(i, name, limit, source, criticality="major"):
    return dict(
        id=f"R{i}",
        parameter=name,
        limit=limit,
        criticality=criticality,
        monitor="Record per node and per batch.",
        source=source,
    )


def safety_review(text):
    return (
        text.replace(
            "pull 120–122°F chef (142°F USDA); rest 3 min.",
            "quality carryover estimate only. Government consumer endpoint for finfish is 145°F.",
        )
        .replace(
            "5 min rest clears FSIS 7-log:",
            "site validation and measured cold-point dwell required:",
        )
        .replace("FSIS 7-log cleared", "measure the cold-point dwell under the validated process")
    )


def handbook():
    tables = {}
    for name, prefix in [
        ("cookware", "Cookware Materials"),
        ("diffusion", "Fickian Diffusion"),
        ("proteins", "Protein Denaturation"),
        ("starches", "Carbohydrates:"),
        ("TAB-4.1", "TAB-4.1"),
    ]:
        tables[name] = table(prefix)
    for i in range(2, 6):
        body = section(f"TAB-4.{i}")
        items = [v.strip("- ").strip() for v in re.split(r" \| |\n", body) if v.strip()]
        rows = []
        for item in items:
            name, sep, description = item.partition(": ")
            rows.append(
                {
                    "subject": name.strip("*"),
                    "value": description if sep else item,
                    "reference": f"TAB-4.{i}",
                }
            )
        tables[f"TAB-4.{i}"] = rows
    for row in tables["TAB-4.5"]:
        row["value"] = safety_review(row["value"])
    return {
        "safety_authorities": [
            "KPS-3101",
            "https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures",
            "https://fsistraining.fsis.usda.gov/pluginfile.php/17041/mod_resource/content/2/Appendix-A%20.pdf",
        ],
        "tables": tables,
        "water": {
            "latent_heat_j_g": 2257,
            "specific_heat_j_g_k": 4.184,
            "standard_pressure_kpa": 101.325,
            "boiling_equation": "Antoine, pressure in mmHg",
        },
        "euc": {
            "imp_coefficient": 1218,
            "gmp_relative_weight": 2.30,
            "gmp_coefficient_rounded": 2801,
        },
        "ethanol_simmer": {
            "minutes": [15, 30, 60, 90, 120, 150],
            "retained_pct": [40, 35, 25, 20, 10, 5],
        },
        "references": dict(
            re.findall(
                r"`(REF-\d\d)` (.*?)(?=; `REF-|\.\n|$)", section("Reference Registry") + "\n", re.M
            )
        ),
        "basis": {"equations": "C", "tabulated_typical_values": "T", "governing_limits": "S"},
        "source_kind": {"empirical_literature": "LIT", "government_tables": "GOV"},
    }


def build():
    registry_file = ASSETS / "registry.json"
    index_file = WEB / "src/lib/stack2-index.json"
    registry = {r["id"]: r for r in json.loads(registry_file.read_bytes())}
    index = {r["id"]: r for r in json.loads(index_file.read_bytes())}

    def emit(id_, title, summary, sections, data, refs):
        family = id_.split("-")[0]
        uri = "kf:spec:" + id_.lower()
        if id_ in index and index[id_]["source"] != str(SOURCE):
            raise ValueError(f"Reserved document ID {id_}")
        ref_list = [dict(ref=r, internal=True) for r in refs]
        doc = dict(
            id=id_,
            title=title,
            type=family,
            type_name=FAMILIES[family],
            rev="NC",
            status="DRAFT",
            date="2026-12-13",
            derivation="drafted_llm",
            summary=summary,
            uri=uri,
            references=ref_list,
            source=str(SOURCE),
            source_sha256=SOURCE_HASH,
            data=data,
        )
        md = (
            f"# {id_} {title}\n\n> Draft · Rev NC. {summary}\n\n"
            + "\n\n".join(f"## {i}. {name}\n\n{body}" for i, (name, body) in enumerate(sections, 1))
            + "\n"
        )
        stem = ASSETS / "specs" / family / id_
        stem.with_suffix(".md").write_text(md)
        stem.with_suffix(".json").write_bytes(encoded(doc))
        digest = hashlib.sha256(md.encode()).hexdigest()
        registry[id_] = {
            k: doc[k]
            for k in (
                "id",
                "type",
                "title",
                "rev",
                "status",
                "date",
                "derivation",
                "uri",
                "source",
                "summary",
            )
        }
        registry[id_].update(configurations=0, text_sha256=digest)
        index[id_] = dict(
            id=id_,
            title=title,
            family=FAMILIES[family],
            summary=summary,
            sections=[
                dict(id=anchor, title=name)
                for anchor, (name, _) in zip(
                    data.get("section_ids", [f"section-{i + 1}" for i in range(len(sections))]),
                    sections,
                    strict=True,
                )
            ],
            configs=[],
            refs=refs,
            uri=uri,
            source=str(SOURCE),
            sourceHash=SOURCE_HASH,
            textHash=digest,
        )

    rules = []
    sections = [
        ("Scope and precedence", PRECEDENCE),
        (
            "State propagation",
            "Process nodes inherit state from their material inputs in topological order. Weight concentrations by incoming mass. Unknown inputs propagate as unknown. Time and dependency edges alone convey no mass. Evaluate safety on each applicable branch before release.",
        ),
    ]
    for row, repair in zip(table("3.2 Deterministic"), REPAIRS, strict=True):
        group, code, pattern, invariant = row.values()
        code = code.strip("`")
        severity = (
            "safety" if code == "PHY-W3" else "minor" if code in ("PHY-W1", "PHY-R4") else "major"
        )
        rules.append(
            dict(
                id=code,
                category=group,
                trigger=pattern,
                invariant=invariant,
                criticality=severity,
                repair=repair,
            )
        )
        sections.append(
            (
                code,
                f"{pattern}. {invariant}.\n\nCriticality: {severity}. PTFE overheating is safety-critical under PHY-T2.\n\nRecovery: {repair}",
            )
        )
    sections.append(
        (
            "Tier 1P eligibility",
            "Require completed structural, mass-balance, and allergen lint, applicable physics inputs and zero major or safety violations. Unknown safety evidence blocks eligibility. A planned target does not establish batch conformance.",
        )
    )
    emit(
        "KSP-0007",
        "Culinary Physics State Propagation and Deterministic DAG Linting",
        "Propagate material state along recipe edges and evaluate deterministic physics constraints.",
        sections,
        dict(
            rules=rules,
            section_ids=["section-1", "section-2"]
            + ["R-" + r["id"][4:] for r in rules]
            + ["eligibility"],
        ),
        ["KSP-0001", "KSP-0002", "KSP-0006", "KPS-3101", "KHB-0003"],
    )
    values = handbook()
    sections = [
        ("Scope", PRECEDENCE),
        (
            "Basis and provenance",
            "Calculated values use basis C. Typical values use T. Governing specification limits use S. LIT and GOV identify the source class. The monograph reference registry includes bibliographic citations only.",
        ),
    ]
    for prefix in [
        "Cookware Materials",
        "The 212°F",
        "Fickian Diffusion",
        "Protein Denaturation",
        "Carbohydrates:",
        *(f"TAB-4.{i}" for i in range(1, 6)),
        "Reference Registry",
    ]:
        sections.append((prefix, safety_review(section(prefix))))
    emit(
        "KHB-0003",
        "Handbook, Volume III — Culinary Physics, Thermodynamics and Flavor Engineering",
        "Reference material properties, transformation windows, service ratios and sensory models.",
        sections,
        values,
        ["KSP-0002", "KPS-3101"],
    )
    if len(OPERATIONS) != 30:
        raise ValueError("Incomplete unit-operation source")
    for i, ((uo, title, body), capability, mechanism) in enumerate(
        zip(OPERATIONS, CAPABILITIES, MECHANISMS, strict=True), 1
    ):
        procedure, _, repair = body.partition("Recovery: ")
        limits, _, gate = procedure.partition("Gate: ")
        limits = safety_review(limits.strip())
        if not gate:
            gate = {
                "UO-05": "Measure the prepared piece thickness distribution.",
                "UO-28": "Taste at the recorded serving temperature.",
                "UO-30": "Record calibrated pH and the governing validated process controls.",
            }[uo]
        doc_id = f"KPS-{3200 + i}"
        params = [
            requirement(1, "Operating conditions", limits, "KHB-0003"),
            requirement(2, "Completion gate", gate.strip(), uo),
            requirement(
                3, "Applicable safety controls", PRECEDENCE, "KPS-3101 / KAS-0000", "safety"
            ),
        ]
        binding = dict(
            process_spec_ref="kf:spec:" + doc_id.lower(),
            uo_id=uo,
            hardware_capabilities=[capability],
        )
        output = dict(
            state=gate.strip(),
            allergen="Retain input assessments and station cross-contact evidence.",
            texture=gate.strip(),
            nutrition="Use measured yield and documented retention factors.",
            yield_basis="Measured mass at operation exit.",
            lethality="Evaluate the applicable KPS-3101 class independently.",
        )
        output["yield"] = output.pop("yield_basis")
        bodies = [
            f"{mechanism}. {title}.",
            "KSP-0007, KHB-0003, KPS-3101 and applicable KAS.",
            "Record input identity, mass, temperature and formulation.",
            capability,
            "The operator records the completion gate and the batch measurements.",
            limits,
            "| ID | Parameter | Limit |\n| --- | --- | --- |\n"
            + "\n".join(
                f"| {p['id']} | {p['parameter']} | {p['limit'].replace('|', '&#124;')} |"
                for p in params
            ),
            gate.strip(),
            "Demonstrate the procedure on representative loads with the declared equipment.",
            gate.strip(),
            repair,
            "Record input and output state, station, times, observations and deviations.",
            json.dumps(binding, indent=2),
        ]
        emit(
            doc_id,
            title,
            f"{uo} defines operating conditions, completion and recovery for {title.lower()}.",
            list(zip(KPS_HEADINGS, bodies, strict=True)),
            dict(classes=[], parameters=params, output=output, dag=binding, mechanism=mechanism),
            ["KSP-0007", "KPS-3101", "KHB-0003"],
        )
    for i, (title, method, records, ref) in enumerate(METHODS, 5101):
        emit(
            f"KTM-{i}",
            title,
            f"Test procedure for {title.lower()} under recorded service conditions.",
            [
                ("Scope", title),
                ("Measurement procedure", method),
                ("Result and uncertainty", records),
                (
                    "Acceptance",
                    "Compare the result and its uncertainty with the applicable process specification.",
                ),
            ],
            dict(procedure=method, records=records),
            [ref],
        )
    registry_file.write_bytes(encoded(list(registry.values())))
    index_file.write_bytes(encoded(list(index.values())))
    (ASSETS / "monograph.md").write_bytes((ROOT / SOURCE).read_bytes())
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "PhysicsStateV1",
        "type": "object",
        "additionalProperties": False,
        "properties": {},
    }
    for key, (low, high) in STATE_FIELDS.items():
        field = {"type": ["number", "null"], "minimum": low}
        if high is not None:
            field["maximum"] = high
        schema["properties"][key] = field
    for key in ("emulsion_phase", "viscosity_regime"):
        schema["properties"][key] = {"type": ["string", "null"]}
    schema_path = ASSETS / "schemas/kff/physics-state.v1.json"
    schema_path.write_bytes(encoded(schema))
    schema_index = ASSETS / "schemas/index.json"
    catalog = json.loads(schema_index.read_bytes())
    catalog["schemas"] = [s for s in catalog["schemas"] if s["title"] != schema["title"]]
    catalog["schemas"].append(
        dict(
            title=schema["title"],
            path="kff/" + schema_path.name,
            sha256=hashlib.sha256(schema_path.read_bytes()).hexdigest(),
        )
    )
    dag_contract = ASSETS / "schemas/kff/dag.v1.1.json"
    title = json.loads(dag_contract.read_bytes())["title"]
    catalog["schemas"] = [entry for entry in catalog["schemas"] if entry["title"] != title]
    catalog["schemas"].append(
        {
            "title": title,
            "path": "kff/dag.v1.1.json",
            "sha256": hashlib.sha256(dag_contract.read_bytes()).hexdigest(),
        }
    )
    schema_index.write_bytes(encoded(catalog))
    (ASSETS / "README.txt").write_text(
        f"Knowing Food · Stack 2 · Rev NC\n{len(registry)} draft documents. See registry.json for hashes and review status.\n"
    )
    archive = ASSETS / "definitions.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for file in sorted(ASSETS.rglob("*")):
            if file.is_file() and file != archive:
                entry = zipfile.ZipInfo(
                    file.relative_to(ASSETS).as_posix(), (2026, 12, 13, 0, 0, 0)
                )
                bundle.writestr(entry, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    metadata = WEB / "src/lib/stack2.ts"
    metadata.write_text(
        re.sub(
            r'(stack2ArchiveHash =\s*")[a-f0-9]{64}',
            lambda m: m[1] + hashlib.sha256(archive.read_bytes()).hexdigest(),
            metadata.read_text(),
        )
    )


if __name__ == "__main__":
    build()
