"""Edition-pinned public facts used by the API, workbench and migration."""

import json
from pathlib import Path
from typing import Any

CATALOG: dict[str, Any] = json.loads(Path(__file__).with_name("catalog-v1.json").read_text())
RULES = {r["id"]: r for r in CATALOG["rules"]}
OPS = {r["op_id"]: r for r in CATALOG["operations"]}
