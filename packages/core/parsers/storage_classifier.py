import re
from typing import Literal

from packages.core.enums import ItemDomain
from packages.core.schemas import StorageProfile


def classify_storage(raw: str | None) -> tuple[StorageProfile, ItemDomain | None]:
    label = (raw or "").upper()
    zone: Literal["ambient", "refrigerated", "frozen"] | None = None
    if re.match(r"\s*REF(?:RIGERATED)?\b", label):
        zone = "refrigerated"
    elif re.match(r"\s*FROZEN\b", label):
        zone = "frozen"
    elif re.match(r"\s*(?:DRY|AMBIENT)\b", label):
        zone = "ambient"
    flags = [
        flag
        for pattern, flag in (
            (r"\bDAIRY\b", "dairy"),
            (r"\bRAW\b", "raw"),
            (r"\bHI(?:GH)? HUMIDITY\b", "hi_humidity"),
            (r"\bICE (?:CRM|CREAM)\b", "ice_cream"),
            (r"\bUHT\b", "uht"),
        )
        if re.search(pattern, label)
    ]
    temp_min = temp_max = None
    if zone in {"refrigerated", "frozen"}:
        match = re.search(r"(-?\d+(?:\.\d+)?)(?:\s*(?:-|TO)\s*(-?\d+(?:\.\d+)?))?", label)
        if match:
            temp_min = float(match[1]) if match[2] else None
            temp_max = float(match[2] or match[1])
    domain = None
    for pattern, candidate in (
        (r"\b(?:AEROSOL|CHEMICAL|SANITIZER)\b", ItemDomain.NON_FOOD_CHEMICAL),
        (r"\b(?:EQUIP(?:MENT)?|SUPPLIES)\b", ItemDomain.NON_FOOD_EQUIPMENT),
        (r"\b(?:NON[ -]?FOOD|DISPOSABLES?)\b", ItemDomain.NON_FOOD_DISPOSABLE),
        (r"\bFOOD\b", ItemDomain.FOOD),
    ):
        if re.search(pattern, label):
            domain = candidate
            break
    if domain is None and zone in {"refrigerated", "frozen"}:
        domain = ItemDomain.FOOD
    return StorageProfile(
        zone=zone,
        temp_min_f=temp_min,
        temp_max_f=temp_max,
        handling_flags=flags,
        raw_label=raw,
        confidence=0.9 if zone else None,
    ), domain
