"""Measured USDA ingredient composition indexed by the original FDC identifier."""

import json
from pathlib import Path

ROOT = Path(__file__).parent
FOODS = {
    fdc_id: row
    for archive in ("ingredients.json", "sr-ingredients.json")
    for fdc_id, row in json.loads((ROOT / archive).read_bytes())["foods"].items()
}
