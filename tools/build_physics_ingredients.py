"""Export Foundation Foods water measurements from the pinned, archived USDA release."""

import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

DIGEST = "dd414cc9f1a132626bad354ef6655972c78b44aff14f16114dc899708663c579"
SOURCE = (
    "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_foundation_food_json_2026-10-29.zip"
)
DEST = Path(__file__).resolve().parents[1] / "services/physics/ingredients.json"


SR_SHA = "0fe8ae486a2c8eb42cb96413f058deb51863a46c8fb8eeb4b1fb45006dd338ef"
SR_IDS = {
    170499,
    171925,
    173195,
    172884,
    172883,
    171583,
    169599,
    167747,
    170416,
    170931,
    172232,
    174183,
    172240,
    169760,
    173470,
    172473,
    172241,
    169640,
    168436,
    168931,
}
SR_SOURCE = "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_json_2018-04.zip"


def export(archive, supplemental=False):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != (SR_SHA if supplemental else DIGEST):
        raise ValueError("USDA release checksum mismatch")
    records = {}
    with ZipFile(archive) as z:
        foods = json.loads(z.read(z.namelist()[0]))[
            "SRLegacyFoods" if supplemental else "FoundationFoods"
        ]
    for row in foods:
        if supplemental and row["fdcId"] not in SR_IDS:
            continue
        facts = {}
        for n in row["foodNutrients"]:
            nutrient = n["nutrient"]
            if (
                nutrient["id"] in (1051, 1004)
                and nutrient["unitName"].lower() == "g"
                and n.get("amount") is not None
            ):
                facts["moisture_pct" if nutrient["id"] == 1051 else "total_fat_g_100g"] = n[
                    "amount"
                ]
        records[str(row["fdcId"])] = {
            "name": row["description"],
            "category": row["foodCategory"]["description"],
            **facts,
        }
    digest = SR_SHA if supplemental else DIGEST
    result = {
        "source_url": SR_SOURCE if supplemental else SOURCE,
        "source_system": "usda_fdc",
        "license": "PUBLIC_DOMAIN_US_GOV",
        "archive_sha256": digest,
        "raw_s3_key": f"usda_fdc/{digest}.zip",
        "retrieved_at": "2026-12-14T04:59:53Z" if supplemental else "2026-12-14T04:25:51Z",
        "foods": records,
    }
    dest = DEST.with_name("sr-ingredients.json") if supplemental else DEST
    dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    export(Path(sys.argv[1]), supplemental="--sr" in sys.argv[2:])
