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


def export(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("USDA release checksum mismatch")
    records = {}
    with ZipFile(archive) as z:
        foods = json.loads(z.read("FoodData_Central_foundation_food_json_2026-10-29.json"))[
            "FoundationFoods"
        ]
    for row in foods:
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
    result = {
        "source_url": SOURCE,
        "source_system": "usda_fdc",
        "license": "PUBLIC_DOMAIN_US_GOV",
        "archive_sha256": DIGEST,
        "raw_s3_key": f"usda_fdc/{DIGEST}.zip",
        "retrieved_at": "2026-12-14T04:25:51Z",
        "foods": records,
    }
    DEST.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    export(Path(sys.argv[1]))
