"""Label screening. Flags describe lexical matches, never dietary certification."""

import re
import unicodedata
from collections.abc import Iterable

from packages.core.schemas.diets import DietAdditiveFlags

RULE_VERSION = "diet_facets_v2"
GROUPS = {
    "phosphate": (
        "phosphoric acid",
        "sodium acid pyrophosphate",
        "sodium tripolyphosphate",
        "sodium hexametaphosphate",
        "sodium phosphate",
        "sodium phosphates",
        "monosodium phosphate",
        "disodium phosphate",
        "trisodium phosphate",
        "dicalcium phosphate",
        "tricalcium phosphate",
        "monocalcium phosphate",
        "potassium phosphate",
        "tetrasodium pyrophosphate",
        "aluminum phosphate",
        "calcium acid pyrophosphate",
    ),
    "kcl": ("potassium chloride", "kcl", "lite salt", "salt substitute"),
    "dye": (
        "red 40",
        "red 3",
        "yellow 5",
        "yellow 6",
        "blue 1",
        "blue 2",
        "green 3",
        "titanium dioxide",
    ),
    "sweetener": (
        "aspartame",
        "sucralose",
        "acesulfame k",
        "acesulfame potassium",
        "saccharin",
        "neotame",
    ),
    "hfcs": ("hfcs", "high fructose corn syrup"),
    "trans": ("partially hydrogenated",),
    "preservative": (
        "bha",
        "bht",
        "tbhq",
        "propyl gallate",
        "butylated hydroxyanisole",
        "butylated hydroxytoluene",
        "tertiary butylhydroquinone",
    ),
    "animal": (
        "gelatin",
        "gelatine",
        "whey",
        "casein",
        "caseinate",
        "caseinates",
        "carmine",
        "cochineal",
        "e120",
        "shellac",
        "confectioner's glaze",
        "isinglass",
        "lanolin",
        "animal rennet",
        "lard",
        "tallow",
        "suet",
        "anchovy",
        "anchovies",
        "bonito",
    ),
    "ambiguous": ("l cysteine", "mono and diglycerides", "monoglycerides", "diglycerides"),
    "haram": (
        "pork",
        "bacon",
        "ham",
        "lard",
        "gelatin",
        "gelatine",
        "ethanol",
        "alcohol",
        "wine",
        "beer",
        "rum",
        "bourbon",
        "brandy",
        "sherry",
        "mirin",
        "vanilla extract",
        "wine vinegar",
    ),
}


def normalized(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("’", "'")
    value = re.sub(r"[‐‑–—-]", " ", value)
    value = re.sub(r"(red|yellow|blue|green)\s*(?:no\.?\s*|#\s*)?(\d+)", r"\1 \2", value)
    return " ".join(value.split())


PATTERNS = {
    group: [(word, re.compile(r"(?<!\w)" + re.escape(word) + r"(?!\w)")) for word in words]
    for group, words in GROUPS.items()
}


def classify_additives(
    ingredient_statement_raw: str | None,
    ingredient_names: Iterable[str] = (),
) -> DietAdditiveFlags:
    """Scan the raw statement plus every reachable ingredient name from its formulation."""
    if not ingredient_statement_raw or not ingredient_statement_raw.strip():
        return DietAdditiveFlags()
    label = "\n".join(normalized(name) for name in (ingredient_statement_raw, *ingredient_names))
    hits = {
        k: [word for word, regex in patterns if regex.search(label)]
        for k, patterns in PATTERNS.items()
    }
    animal: bool | None = bool(hits["animal"])
    if not animal and hits["ambiguous"]:
        animal = None
    return DietAdditiveFlags(
        has_inorganic_phosphate_additive=bool(hits["phosphate"]),
        matched_phosphate_tokens=hits["phosphate"],
        has_kcl_salt_substitute=bool(hits["kcl"]),
        has_artificial_dye=bool(hits["dye"]),
        has_artificial_sweetener=bool(hits["sweetener"]),
        has_hfcs=bool(hits["hfcs"]),
        has_trans_fat=bool(hits["trans"]),
        has_synthetic_preservative=bool(hits["preservative"]),
        has_hidden_animal_derivative=animal,
        hidden_animal_tokens=hits["animal"] + hits["ambiguous"],
        has_trace_ethanol_or_haram=True
        if hits["haram"]
        else (None if hits["ambiguous"] else False),
        haram_tokens=hits["haram"],
    )
