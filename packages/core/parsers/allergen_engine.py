import re
from collections.abc import Mapping
from uuid import UUID

from packages.core.enums import AllergenCode as Code
from packages.core.enums import AllergenState as State
from packages.core.enums import VerificationTier, state_from_source
from packages.core.schemas import AllergenAssessmentDTO

SYNONYMS = {
    Code.MILK: r"milk|buttermilk|whey|casein(?:ates?)?|cream|butter|cheese|yogurt|lactose",
    Code.EGGS: r"eggs?|albumen|ovalbumin|mayonnaise",
    Code.FISH: r"fish|anchov(?:y|ies)|salmon|cod|tuna|pollock|tilapia|trout|haddock",
    Code.CRUSTACEAN_SHELLFISH: r"crustaceans?|shellfish|shrimp|crabs?|lobsters?|crayfish|prawns?",
    Code.TREE_NUTS: r"tree nuts?|almonds?|cashews?|walnuts?|pecans?|pistachios?|hazelnuts?|macadamias?|brazil nuts?",
    Code.PEANUTS: r"peanuts?|groundnuts?",
    Code.WHEAT: r"wheat|durum|semolina|spelt|farro",
    Code.SOYBEANS: r"soy(?:beans?)?|soya|(?<!sunflower )lecithin|tofu|edamame|miso",
    Code.SESAME: r"sesame|tahini|benne",
    Code.GLUTEN: r"gluten|wheat|barley|rye|spelt|durum|semolina",
    Code.SULFITES: r"sulfi?tes?|sulphites?|metabisulfi?te|sulfur dioxide",
    Code.MUSTARD: r"mustard",
    Code.CELERY: r"celery|celeriac",
    Code.LUPIN: r"lupins?|lupines?",
    Code.MOLLUSCS: r"mollus[ck]s?|clams?|mussels?|oysters?|scallops?|squid|octopus",
}
CLAUSES = re.compile(
    r"\b(may contain|contains\s*:|processed on (?:the same|shared) equipment|"
    r"manufactured in (?:a|the same|shared) facility)\b(?<!:)\s*:?|\bcontains\s*:",
    re.I,
)
STRUCTURED = {
    "M": State.MAY_CONTAIN_SHARED_EQUIPMENT,
    "MC": State.MAY_CONTAIN_SHARED_EQUIPMENT,
    "SF": State.MAY_CONTAIN_SHARED_FACILITY,
}
SEVERITY = {
    state: i
    for i, state in enumerate(
        (
            State.UNKNOWN,
            State.NOT_INTENTIONALLY_INCLUDED,
            State.MAY_CONTAIN_SHARED_FACILITY,
            State.MAY_CONTAIN_SHARED_EQUIPMENT,
            State.CONTAINS,
        )
    )
}


def mentions(text: str) -> set[Code]:
    # Strip negative claims so e.g. “milk-free” is neither a presence nor safety assertion.
    text = re.sub(r"\b[\w-]+[ -]free\b|\b(?:no|without|free of)\b[^.;\n]*", "", text.lower())
    return {code for code, pattern in SYNONYMS.items() if re.search(rf"\b(?:{pattern})\b", text)}


def text_signals(text: str) -> dict[Code, tuple[State, str]]:
    matches = list(CLAUSES.finditer(text))
    sections = [(State.CONTAINS, text[: matches[0].start()] if matches else text)]
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        lead = match.group().lower()
        state = (
            State.CONTAINS
            if lead.startswith("contains")
            else State.MAY_CONTAIN_SHARED_FACILITY
            if lead.startswith("manufactured")
            else State.MAY_CONTAIN_SHARED_EQUIPMENT
        )
        sections.append((state, text[match.end() : end]))
    findings: dict[Code, tuple[State, str]] = {}
    for state, section in sections:
        for code in mentions(section):
            if code not in findings or SEVERITY[state] > SEVERITY[findings[code][0]]:
                findings[code] = state, section.strip()
    return findings


def assess_allergens(
    evidence_id: UUID, text: str = "", codes: Mapping[Code, str | None] | None = None
) -> list[AllergenAssessmentDTO]:
    signals = text_signals(text)
    results = []
    for code in Code:
        raw = (codes or {}).get(code)
        structured = STRUCTURED.get((raw or "").strip().upper(), state_from_source(raw))
        signal, excerpt = signals.get(code, (State.UNKNOWN, ""))
        if SEVERITY[signal] > SEVERITY[structured]:
            structured, raw = signal, f"label text: {excerpt}"
        results.append(
            AllergenAssessmentDTO(
                allergen_code=code,
                state=structured,
                source_code_raw=raw,
                confidence_score=0
                if structured == State.UNKNOWN
                else (0.85 if raw and raw.startswith("label text:") else 1.0),
                verification_tier=VerificationTier.SOURCE_REPORTED,
                evidence_id=evidence_id,
            )
        )
    return results
