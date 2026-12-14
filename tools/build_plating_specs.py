"""Render the edition-pinned plating registry into the existing Stack 2 reader and archive."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps/web"
ASSETS = WEB / "public/specifications/stack2"
SOURCE = "packages/core/gastrophysics/catalog-v1.json"
FAMILIES = {
    "KSP": "Standard Practice",
    "KHB": "Handbook",
    "KPS": "Process Specification",
    "KTM": "Test Method",
    "KKQ": "Qualification",
}
METHODS = [
    (
        "Calibrated CIELAB and vessel contrast",
        "Calibrate to a common reference white. Measure adjacent surfaces and test both clinical LRV gaps.",
        [17, 19, 38],
    ),
    (
        "Sauce yield stress and slump",
        "Measure the flow curve at service temperature, fit the yield stress and verify the deposited shape after straining.",
        [20],
    ),
    (
        "Vessel contact and thermal survival",
        "Record vessel temperature, mass, geometry and timed probe measurements. Compare with the Table 4.4 simulation.",
        [19, 24, 25],
    ),
    (
        "Adult Level 4 and Level 5 plating checks",
        "At serving temperature record fork-drip, fork-pressure, spoon-tilt, particle size and free liquid after tilting. Block an unverified batch.",
        [18],
    ),
    (
        "Calibrated overhead pass photography",
        "Fit the plate ellipse, segment the well, compare the clean rim against its reference and inspect directional highlights and free liquid.",
        [4, 5, 35, 37, 38],
    ),
    (
        "Sensory balance and ferrous iron",
        "Record the sensory vector and measured beverage iron. Screen marine lipids for iron contact and spicy components for ethanol.",
        [33, 34],
    ),
    (
        "Clinical plating station qualification",
        "Demonstrate KPS-3323 through KPS-3325 on adult Level 4 and 5 batches. Record independent bedside test results and the two contrast measurements.",
        [17, 18],
    ),
    (
        "Pass lighting qualification",
        "Measure 2700–3500 K at plate height. Target CRI 95 and R9 80 for meat and fine dining, CRI 90 and R9 50 for produce and memory care. Inspect glare.",
        [17, 19],
    ),
]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def table_text(table):
    def row(cells):
        return "| " + " | ".join(str(c).replace("|", "&#124;") for c in cells) + " |"

    return "\n".join(
        [
            row([*table["columns"], "Pedigree"]),
            row(["---"] * (len(table["columns"]) + 1)),
            *[
                row(
                    [
                        *r["cells"],
                        ", ".join(r["ref_ids"])
                        + " · "
                        + r["basis"]
                        + " · "
                        + r["replication_caveat"],
                    ]
                )
                for r in table["rows"]
            ],
        ]
    )


def build():
    source = (ROOT / SOURCE).read_bytes()
    data = json.loads(source)
    tables = data["tables"]
    index_path = WEB / "src/lib/stack2-index.json"
    registry_path = ASSETS / "registry.json"
    index = {r["id"]: r for r in json.loads(index_path.read_bytes())}
    registry = {r["id"]: r for r in json.loads(registry_path.read_bytes())}
    heads = re.findall(r"^## \d+\. (.+)$", (ASSETS / "specs/KPS/KPS-3101.md").read_text(), re.M)
    spec_refs = {}

    def emit(id_, title, sections, facts, ref_ids, links):
        if id_ in index and index[id_]["source"] != SOURCE:
            raise ValueError("Reserved document ID " + id_)
        family = id_.split("-")[0]
        myths = [m["myth_id"] for m in data["myths"] if id_ in m["linked_spec_ids"]]
        ref_ids = sorted(set(ref_ids))
        spec_refs[id_] = ref_ids
        summary = sections[0][1].split("\n")[0][:260]
        base = dict(
            id=id_,
            type=family,
            title=title,
            rev="NC",
            status="DRAFT",
            date="2026-12-14",
            derivation="drafted_llm",
            uri="kf:spec:" + id_.lower(),
            source=SOURCE,
            summary=summary,
        )
        doc = base | dict(
            type_name=FAMILIES[family],
            source_sha256=digest(source),
            references=[dict(ref=r, internal=True) for r in links],
            ref_ids=ref_ids,
            related_myth_ids=myths,
            data=facts,
            basis=facts.get("basis", "CRAFT"),
            evidence_tier=facts.get("evidence_tier", "CRAFT_CONSENSUS"),
            pedigree_basis=facts.get("pedigree_basis", "KF-S"),
            replication_caveat=facts.get(
                "replication_caveat",
                "Draft service specification. Validate the operating limits locally.",
            ),
        )
        stem = ASSETS / "specs" / family / id_
        text = (
            "# "
            + id_
            + " "
            + title
            + "\n\n"
            + "\n\n".join(f"## {i}. {h}\n\n{v}" for i, (h, v) in enumerate(sections, 1))
            + "\n\n"
            + " · ".join(f"[{r}](/references#{r.lower()})" for r in ref_ids)
            + "\n"
        )
        stem.with_suffix(".md").write_text(text)
        write_json(stem.with_suffix(".json"), doc)
        registry[id_] = base | dict(configurations=0, text_sha256=digest(text.encode()))
        index[id_] = dict(
            id=id_,
            title=title,
            family=FAMILIES[family],
            summary=summary,
            sections=[dict(id=f"section-{i}", title=h) for i, (h, _) in enumerate(sections, 1)],
            configs=[],
            refs=links,
            uri=base["uri"],
            source=SOURCE,
            sourceHash=digest(source),
            textHash=digest(text.encode()),
        )

    for op in data["operations"]:
        links = ["KSP-0008", "KSP-0009", "KHB-0004", *op["upstream_specs"]]
        params = [
            dict(
                id="R1",
                parameter="Control",
                limit=op["controls"],
                criticality="major",
                source="KHB-0004",
            ),
            dict(
                id="R2",
                parameter="Acceptance",
                limit=op["gates"],
                criticality="major",
                source="KSP-0009",
            ),
        ]
        bodies = [
            op["title"],
            ", ".join(links),
            op["input"],
            "Record vessel, measuring instrument and station.",
            "Identify the operator and record instrument checks.",
            op["controls"],
            op["controls"],
            op["gates"],
            "Repeat on the intended material at its service temperature.",
            op["gates"],
            op["recovery"],
            "Retain the measured values, inputs, vessel and pass decision.",
            op["op_id"]
            + " · applicable upstream operations include "
            + ", ".join(op["upstream"] + op["upstream_plating_operations"]),
        ]
        emit(
            op["id"],
            op["title"],
            list(zip(heads, bodies, strict=True)),
            op
            | dict(
                parameters=params,
                dag=dict(
                    op_id=op["op_id"], upstream=op["upstream"] + op["upstream_plating_operations"]
                ),
            ),
            op["ref_ids"],
            links,
        )

    def allrefs(items):
        return sorted({ref for item in items for ref in item["ref_ids"]})

    groups = [
        (
            "Scope",
            "Reference tables for plating, presentation and pairing under recorded service conditions.",
        )
    ]
    groups += [(name, table_text(t)) for name, t in tables.items()]
    groups += [
        ("Deposition regimes", "\n\n".join(r["description"] for r in data["rheology"])),
        (
            "Bibliography",
            "\n\n".join(
                f"[{r['ref_id']} · {r['title']}]({r['primary_url_or_doi']})\n\n{r['authors']} · {r['publication']} · {r['year']}\n\n{r['replication_caveats']}"
                for r in data["references"]
            ),
        ),
        (
            "Myths",
            "\n\n".join(
                f"**{m['myth_id']} · {m['myth_statement']}**\n\n{m['verdict_badge']} · {m['empirical_truth']}\n\n{m['kitchen_and_api_rule']}\n\n"
                + ", ".join(m["ref_ids"])
                for m in data["myths"]
            ),
        ),
    ]
    emit(
        "KHB-0004",
        "Handbook IV · Gastrophysics of plating and component pairing",
        groups,
        data,
        [r["ref_id"] for r in data["references"]],
        ["KSP-0008", "KSP-0009"],
    )
    emit(
        "KSP-0008",
        "Multi-component plate composition and anti-pairing gates",
        [
            (
                "Scope",
                "Compose a focal anchor, foundation, counterweight, liquid bridge and dual-function accent.",
            ),
            ("Plate roles", table_text(tables["roles"])),
            *[
                (r["id"] + " · " + r["title"], r["mechanism"] + "\n\n" + r.get("recovery", ""))
                for r in data["rules"]
            ],
        ],
        dict(rules=data["rules"], roles=tables["roles"]),
        allrefs(data["rules"]),
        ["KHB-0004"],
    )
    emit(
        "KSP-0009",
        "Terminal plating state, audit and service adaptation",
        [
            (
                "Scope",
                "Record terminal optical, thermal and physical measurements for each proposed service.",
            ),
            (
                "Terminal state",
                "Attach the typed plating state to the final node after the cooking processes. Retain its vessel identity, optical and thermal measurements, and station observations. Unmeasured fields stay null. See [the wire schema](/specifications/stack2/schemas/kff/plating-state.v1.json).",
            ),
            ("Rubric", table_text(tables["rubric"])),
            (
                "Release bands",
                "85–100 is pass-ready, 70–84 serviceable, 50–69 deficient and below 50 a hold. Release requires all station gates. Any failed clinical safety gate produces zero and a KNC.",
            ),
            ("Adaptation", table_text(tables["4.5"])),
            (
                "Clinical release",
                "Hold the plate on a missing or failed bedside test. A recorded hazard overrides all visual and pairing points.",
            ),
        ],
        dict(
            rubric=tables["rubric"],
            translation=tables["4.5"],
            plating_state=json.loads((ASSETS / "schemas/kff/plating-state.v1.json").read_text()),
        ),
        allrefs(tables["rubric"]["rows"] + tables["4.5"]["rows"]),
        ["KHB-0004", "KSP-0008"],
    )
    limits = [
        "Food/vessel ΔE00 ≥20 and adjacent ΔE00 ≥15 in standard service. In memory care both food/vessel and vessel/table must differ by at least 30 LRV points.",
        "Verify the intended deposition window. Swoosh requires 18–35 Pa and transit ≤90 s. Dots require 20–55 Pa. Record the sieve and measured yield stress.",
        "Log cold and pre-warmed readings beside the 3-minute and 5-minute predictions. Record the time to 57.2°C and check the food at the pass.",
        "Require every bedside check. Adult Level 5 particles must be ≤4 mm, Level 4 must be smooth. Reject free liquid after a 45° tilt, rigid gels and foam.",
        "Use an overhead calibrated sRGB image and aligned label mask. Require ellipse intersection-over-union ≥0.95. Each connected rim anomaly above ΔE00 4 requires correction. Record IR and physical checks separately.",
        "For a marine lipid pairing require measured iron below 1.5 mg/L. Check acidity, sweetness, tannins and ethanol against the measured dish profile.",
        "Verify both 30-point LRV boundaries and every applicable physical test at service temperature. Correct the station and requalify on failure.",
        "Check CCT, CRI and R9 independently at plate height. Correct glare and repeat the readings after changing a light source.",
    ]
    for i, (title, body, ns) in enumerate(METHODS):
        id_ = f"KTM-{5201 + i}" if i < 6 else f"KKQ-{5101 + i - 6}"
        emit(
            id_,
            title,
            [
                ("Scope", body),
                ("Records", "Retain instrument, calibration, observed values and disposition."),
                ("Acceptance", limits[i]),
            ],
            dict(procedure=body, acceptance=limits[i]),
            [f"REF-P{n:02}" for n in ns],
            ["KHB-0004", "KSP-0009"] + (["KPS-3323", "KPS-3324", "KPS-3325"] if i == 6 else []),
        )
    write_json(index_path, list(index.values()))
    write_json(registry_path, list(registry.values()))
    public = WEB / "public/gastrophysics"
    public.mkdir(exist_ok=True)
    reverse = {
        r["ref_id"]: [k for k, v in spec_refs.items() if r["ref_id"] in v]
        + [
            x.get("id") or x["myth_id"]
            for x in data["rules"] + data["myths"]
            if r["ref_id"] in x["ref_ids"]
        ]
        for r in data["references"]
    }
    write_json(public / "edition.json", data | dict(reverse_traceability=reverse))
    (ASSETS / "README.txt").write_text(
        f"Knowing Food · Stack 2 · Rev NC\n{len(registry)} draft documents. See registry.json for hashes and review status.\n"
    )
    state_path = ASSETS / "schemas/kff/plating-state.v1.json"
    state = json.loads(state_path.read_text())
    dag_path = ASSETS / "schemas/kff/dag.v1.1.json"
    contract = json.loads(dag_path.read_text())
    contract["$defs"]["PlatingState"] = state
    for node in ("ProcessNode", "ConsumptionNode"):
        contract["$defs"][node]["properties"]["plating_state"] = {"$ref": "#/$defs/PlatingState"}
    write_json(dag_path, contract)
    schema_index = ASSETS / "schemas/index.json"
    schemas = json.loads(schema_index.read_text())
    for path in (dag_path, state_path):
        relative = "kff/" + path.name
        entry = dict(
            title=json.loads(path.read_bytes())["title"],
            path=relative,
            sha256=digest(path.read_bytes()),
        )
        schemas["schemas"] = [e for e in schemas["schemas"] if e["path"] != relative] + [entry]
    write_json(schema_index, schemas)
    archive = ASSETS / "definitions.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for path in sorted(ASSETS.rglob("*")):
            if path.is_file() and path != archive:
                entry = zipfile.ZipInfo(
                    path.relative_to(ASSETS).as_posix(), (2026, 12, 14, 0, 0, 0)
                )
                bundle.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    path = WEB / "src/lib/stack2.ts"
    path.write_text(
        re.sub(
            r'(stack2ArchiveHash =\s*")[a-f0-9]{64}',
            lambda m: m[1] + digest(archive.read_bytes()),
            path.read_text(),
        )
    )


if __name__ == "__main__":
    build()
