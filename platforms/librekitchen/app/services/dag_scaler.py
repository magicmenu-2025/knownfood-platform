from copy import deepcopy
from decimal import Context, Decimal, DecimalException, localcontext
from math import isfinite
from typing import Any

from app.services.dag_models import DagInputError


def scale_graph(graph: dict[str, Any], base: float, target: float) -> dict[str, Any]:
    scaled = deepcopy(graph)
    try:
        with localcontext(Context(prec=40)):
            ratio = Decimal(str(target)) / Decimal(str(base))
            for node in scaled["nodes"]:
                for field in ("quantity", "servings", "output_mass_g"):
                    if field not in node:
                        continue
                    exponent = Decimal(str(node.get("scaling_exponent", 1)))
                    result = float(Decimal(str(node[field])) * (ratio**exponent))
                    if result <= 0 or not isfinite(result):
                        raise DecimalException
                    node[field] = result
    except DecimalException as error:
        raise DagInputError(
            "INVALID_SCALE", "Scaled quantity exceeds the supported range"
        ) from error
    return scaled
