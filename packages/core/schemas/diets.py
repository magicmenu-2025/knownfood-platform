"""DIET/V2 evidence, scoring and constraint contracts."""

from typing import Literal

from pydantic import Field

from packages.core.schemas.profiles import Amount, Contract, Positive

KitchenMode = Literal["home", "commercial"]
Compatibility = Literal["COMPLIANT", "CONDITIONAL", "NON_COMPLIANT", "UNKNOWN"]
Scope = Literal[
    "PER_DAY", "PER_MEAL", "PER_100KCAL", "PER_KG_RBW", "PER_SERVING", "DAILY_VARIANCE_PCT"
]


class AminoAcids(Contract):
    leucine_mg_per_100g: Amount | None = None
    diaas: Amount | None = None
    pdcaas: Amount | None = None
    eaa_profile: dict[str, Amount | None] | None = None


class CarbsFiber(Contract):
    soluble_fiber_g: Amount | None = None
    insoluble_fiber_g: Amount | None = None
    resistant_starch_g: Amount | None = None
    glycemic_index: Amount | None = None
    glycemic_load_per_serving: Amount | None = None


class FodmapProfile(Contract):
    fructans_g: Amount | None = None
    gos_g: Amount | None = None
    lactose_g: Amount | None = None
    excess_fructose_g: Amount | None = None
    sorbitol_g: Amount | None = None
    mannitol_g: Amount | None = None
    data_state: Literal["UNKNOWN", "MEASURED"] = "UNKNOWN"


class Bioactives(Contract):
    oxalate_mg: Amount | None = None
    purine_mg: Amount | None = None
    tyramine_mg: Amount | None = None
    histamine_mg: Amount | None = None
    vitamin_k1_ug: Amount | None = None
    vitamin_k2_ug: Amount | None = None
    phenylalanine_mg: Amount | None = None
    ethanol_pct: Amount | None = Field(default=None, le=100)


class CompoundPhysics(Contract):
    moisture_free_water_ml_per_100g: Amount | None = None
    energy_density_kcal_per_g: Amount | None = None
    ph: Amount | None = Field(default=None, le=14)


class IngredientOrigin(Contract):
    animal_origin_taxonomy: Literal[
        "MAMMALIAN_PORCINE",
        "MAMMALIAN_BOVINE",
        "MAMMALIAN_OTHER",
        "AVIAN",
        "PISCINE",
        "CRUSTACEAN_MOLLUSC",
        "INSECT",
        "DAIRY",
        "EGG",
        "HONEY",
        "NONE",
        "UNKNOWN",
    ] = "UNKNOWN"
    is_pungent_allium: bool | None = None
    is_root_tuber: bool | None = None
    is_fermented: bool | None = None
    contains_furanocoumarins: bool | None = None
    mercury_tier: str | None = None


class DietCompounds(Contract):
    amino_acids: AminoAcids = Field(default_factory=AminoAcids)
    carbs_fiber: CarbsFiber = Field(default_factory=CarbsFiber)
    fodmap_per_100g: FodmapProfile = Field(default_factory=FodmapProfile)
    bioactives_per_100g: Bioactives = Field(default_factory=Bioactives)
    physics: CompoundPhysics = Field(default_factory=CompoundPhysics)
    origin: IngredientOrigin = Field(default_factory=IngredientOrigin)


class DietAdditiveFlags(Contract):
    has_inorganic_phosphate_additive: bool | None = None
    matched_phosphate_tokens: list[str] = Field(default_factory=list)
    has_kcl_salt_substitute: bool | None = None
    has_artificial_dye: bool | None = None
    has_artificial_sweetener: bool | None = None
    has_hfcs: bool | None = None
    has_trans_fat: bool | None = None
    has_synthetic_preservative: bool | None = None
    has_hidden_animal_derivative: bool | None = None
    hidden_animal_tokens: list[str] = Field(default_factory=list)
    has_trace_ethanol_or_haram: bool | None = None
    haram_tokens: list[str] = Field(default_factory=list)
    glp1_compatibility_score: Amount | None = Field(default=None, le=100)
    glp1_subscores: dict[str, float | None] | None = None
    rule_version: Literal["diet_facets_v2"] = "diet_facets_v2"


class PatientContextDTO(Contract):
    weight_kg: Positive | None = None
    reference_body_weight_kg: Positive | None = None
    age_years: Amount | None = None
    is_pregnant: bool | None = None
    is_dialysis: bool | None = None
    urine_output_ml: Amount | None = None
    daily_vit_k_target_ug: Positive | None = None
    prescribed_ketogenic_ratio: Literal[1, 2, 3, 4] | None = None
    prescribed_phenylalanine_mg_day: Positive | None = None
    prescribed_bcaa_mg_day: dict[Literal["leucine_mg", "isoleucine_mg", "valine_mg"], Positive] = (
        Field(default_factory=dict)
    )
    frail_elderly: bool | None = None
    eating_disorder_history: bool | None = None
    insulin_dependent: bool | None = None
    allergen_kas_codes: list[str] = Field(default_factory=list)
    kitchen_mode: KitchenMode = "home"


class ClinicalGovernance(Contract):
    clinical_disclaimer: str = "For clinical decision support. Review source evidence, missing data and patient-specific orders before use."
    requires_rd_supervision: bool
    evidence_citations: list[str]
    calculation_trace: list[str]
