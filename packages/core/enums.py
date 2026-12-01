"""Stable public vocabulary shared by the database and wire contracts."""

from enum import StrEnum


class AllergenCode(StrEnum):
    MILK = "milk"
    EGGS = "eggs"
    FISH = "fish"
    CRUSTACEAN_SHELLFISH = "crustacean_shellfish"
    TREE_NUTS = "tree_nuts"
    PEANUTS = "peanuts"
    WHEAT = "wheat"
    SOYBEANS = "soybeans"
    SESAME = "sesame"
    GLUTEN = "gluten"
    SULFITES = "sulfites"
    MUSTARD = "mustard"
    CELERY = "celery"
    LUPIN = "lupin"
    MOLLUSCS = "molluscs"


class AllergenState(StrEnum):
    CONTAINS = "CONTAINS"
    MAY_CONTAIN_SHARED_EQUIPMENT = "MAY_CONTAIN_SHARED_EQUIPMENT"
    MAY_CONTAIN_SHARED_FACILITY = "MAY_CONTAIN_SHARED_FACILITY"
    NOT_INTENTIONALLY_INCLUDED = "NOT_INTENTIONALLY_INCLUDED"
    VERIFIED_FREE_FROM = "VERIFIED_FREE_FROM"
    UNKNOWN = "UNKNOWN"


_SOURCE_STATES = {
    "C": AllergenState.CONTAINS,
    "CONTAINS": AllergenState.CONTAINS,
    "NII": AllergenState.NOT_INTENTIONALLY_INCLUDED,
    "NOT INTENTIONALLY INCLUDED": AllergenState.NOT_INTENTIONALLY_INCLUDED,
    "NOT_INTENTIONALLY_INCLUDED": AllergenState.NOT_INTENTIONALLY_INCLUDED,
    "NK": AllergenState.UNKNOWN,
    "NOT KNOWN": AllergenState.UNKNOWN,
    "UNKNOWN": AllergenState.UNKNOWN,
    "": AllergenState.UNKNOWN,
}


def declared_source_state(raw: str | None) -> AllergenState | None:
    """Return the mandated state for a recognized declaration or missing value."""
    return _SOURCE_STATES.get((raw or "").strip().upper())


def state_from_source(raw: str | None) -> AllergenState:
    """Interpret the C/NII/NK source vocabulary. Silence and new codes fail closed."""
    return declared_source_state(raw) or AllergenState.UNKNOWN


class LicenseTier(StrEnum):
    PUBLIC_DOMAIN_US_GOV = "PUBLIC_DOMAIN_US_GOV"
    PUBLIC_FACTUAL_CLEAN = "PUBLIC_FACTUAL_CLEAN"
    BRAND_CONTRIBUTED_COMMERCIAL = "BRAND_CONTRIBUTED_COMMERCIAL"
    ODBL_SHARE_ALIKE_ISOLATED = "ODBL_SHARE_ALIKE_ISOLATED"


class ItemDomain(StrEnum):
    FOOD = "food"
    BEVERAGE = "beverage"
    SUPPLEMENT = "supplement"
    NON_FOOD_DISPOSABLE = "non_food_disposable"
    NON_FOOD_CHEMICAL = "non_food_chemical"
    NON_FOOD_EQUIPMENT = "non_food_equipment"


class IdentifierType(StrEnum):
    GTIN_14 = "GTIN_14"
    GTIN_12_UPC = "GTIN_12_UPC"
    MFR_ITEM_NUM = "MFR_ITEM_NUM"
    USDA_FDC_ID = "USDA_FDC_ID"
    USDA_CN_NUM = "USDA_CN_NUM"


class PricingUOM(StrEnum):
    CS = "CS"
    EA = "EA"
    LB = "LB"


class Channel(StrEnum):
    RETAIL = "retail"
    FOODSERVICE_BROADLINE = "foodservice_broadline"


class ApiTier(StrEnum):
    FREE = "FREE"
    DEV = "DEV"
    ENTERPRISE = "ENTERPRISE"


class VerificationTier(StrEnum):
    SOURCE_REPORTED = "source_reported"
    VERIFIED = "verified"
    BRAND_ATTESTED = "brand_attested"
    RD_REVIEWED = "rd_reviewed"


class ReviewStatus(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVIEW = "needs_review"
