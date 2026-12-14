"""Generate Stack 2 exports and refresh the shared reader indexes and archive."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

from packages.core.diets.specifications import IDS, specification
from services.api.routers.diets import ResolveStackRequest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps/web"
ASSETS = WEB / "public/specifications/stack2"


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def build():
    catalog_file = ASSETS / "registry.json"
    index_file = WEB / "src/lib/stack2-index.json"
    catalog = {r["id"]: r for r in json.loads(catalog_file.read_bytes())}
    index = {r["id"]: r for r in json.loads(index_file.read_bytes())}
    for identifier in IDS:
        doc = specification(identifier)
        data = doc["data"]
        sections = [("Scope", doc["summary"])]
        if doc["type"] == "KDP":
            sections.append(
                (
                    "Allowables",
                    "\n".join(
                        f"- {b['key']} · {b['scope']} · minimum {b['min']} · maximum {b['max']}"
                        for b in data["bounds"]
                    )
                    or "Review the required observations.",
                )
            )
            sections.append(
                (
                    "Verification",
                    "\n".join("- Require " + t for t in data["require"])
                    or "Apply the cited nutrient and exclusion rules.",
                )
            )
        elif doc["type"] == "KSP":
            sections.extend(
                [
                    (
                        "Constraint intersection",
                        "Combine lower limits with max and upper limits with min on the same basis. Retain exclusive endpoints. An empty intersection requires a documented precedence decision.",
                    ),
                    (
                        "Evidence",
                        "Missing analytical measurements yield UNKNOWN. Equal-priority contradictions require clinical review.",
                    ),
                ]
            )
        else:
            sections.extend(
                [
                    (
                        "Authority ledger",
                        "\n".join(
                            f"- {p['code']} · {p['issuing_body']} · {p['document_title']}"
                            for p in data["authority_ledger"]
                        ),
                    ),
                    (
                        "Clinical tables",
                        "The companion JSON contains the protocol tables, MTM cohorts, IDDSI parameters, drug interactions and score coefficients.",
                    ),
                ]
            )
        md = f"# {identifier} {doc['title']}\n\n> Draft · Rev NC. {doc['summary']}\n\n"
        md += (
            "\n\n".join(f"## {i}. {h}\n\n{body}" for i, (h, body) in enumerate(sections, 1)) + "\n"
        )
        stem = ASSETS / "specs" / doc["type"] / identifier
        stem.parent.mkdir(exist_ok=True)
        stem.with_suffix(".md").write_text(md)
        save(stem.with_suffix(".json"), doc)
        digest = hashlib.sha256(md.encode()).hexdigest()
        catalog[identifier] = {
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
        catalog[identifier].update(configurations=0, text_sha256=digest)
        index[identifier] = dict(
            id=identifier,
            title=doc["title"],
            family=doc["type_name"],
            summary=doc["summary"],
            sections=[dict(id=f"section-{i}", title=h) for i, (h, _) in enumerate(sections, 1)],
            configs=[],
            refs=[v["ref"] for v in doc["references"]],
            uri=doc["uri"],
            source=doc["source"],
            sourceHash=doc["source_sha256"],
            textHash=digest,
        )
    save(catalog_file, list(catalog.values()))
    save(index_file, list(index.values()))
    contract = ASSETS / "schemas/kff/diet-stack.v2.json"
    save(
        contract,
        {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            **ResolveStackRequest.model_json_schema(),
        },
    )
    path = ASSETS / "schemas/index.json"
    schema_index = json.loads(path.read_bytes())
    schema_index["schemas"] = [
        s for s in schema_index["schemas"] if s["path"] != "kff/" + contract.name
    ] + [
        dict(
            title="ResolveStackRequest",
            path="kff/" + contract.name,
            sha256=hashlib.sha256(contract.read_bytes()).hexdigest(),
        )
    ]
    save(path, schema_index)
    (ASSETS / "README.txt").write_text(
        f"Knowing Food · Stack 2 · Rev NC\n{len(catalog)} draft documents. See registry.json for hashes and review status.\n"
    )
    archive = ASSETS / "definitions.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for f in sorted(ASSETS.rglob("*")):
            if f.is_file() and f != archive:
                entry = zipfile.ZipInfo(f.relative_to(ASSETS).as_posix(), (2026, 12, 14, 0, 0, 0))
                z.writestr(entry, f.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    ts = WEB / "src/lib/stack2.ts"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    ts.write_text(
        re.sub(r'(stack2ArchiveHash =\s*")[a-f0-9]{64}', lambda m: m[1] + digest, ts.read_text())
    )


if __name__ == "__main__":
    build()
