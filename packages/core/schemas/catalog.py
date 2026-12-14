from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, Field, JsonValue, model_validator

from packages.core.enums import (
    AllergenCode,
    AllergenState,
    Channel,
    IdentifierType,
    ItemDomain,
    LicenseTier,
    PricingUOM,
    ReviewStatus,
    VerificationTier,
    declared_source_state,
)

from .diets import DietAdditiveFlags, DietCompounds
from .profiles import (
    Confidence,
    Contract,
    NutritionProfile,
    PackagingHierarchy,
    StorageProfile,
    Text,
)

CleanLicense = Literal[
    LicenseTier.PUBLIC_DOMAIN_US_GOV,
    LicenseTier.PUBLIC_FACTUAL_CLEAN,
    LicenseTier.BRAND_CONTRIBUTED_COMMERCIAL,
]
Money = Annotated[Decimal, Field(ge=0)]
Percentage = Annotated[float, Field(ge=0, le=100)]


class NutrientLocator(Contract):
    field: str
    derivation: str | None = None


class FdcNutritionSource(Contract):
    fdc_id: int
    record_url: str
    published: str | None = None
    modified: str | None = None
    evidence_id: UUID
    retrieved_at: AwareDatetime
    checksum: Text
    fields: dict[str, NutrientLocator]


class EvidenceReference(Contract):
    id: UUID
    source_system: Text
    source_url: Text
    license_tier: CleanLicense
    retrieved_at: AwareDatetime
    checksum: Text


class AllergenAssessmentDTO(Contract):
    allergen_code: AllergenCode
    state: AllergenState
    source_code_raw: str | None
    confidence_score: Confidence
    verification_tier: VerificationTier
    evidence_id: UUID

    @model_validator(mode="after")
    def check_source(self) -> Self:
        expected = declared_source_state(self.source_code_raw)
        if expected is not None and self.state != expected:
            raise ValueError("state contradicts source declaration")
        if self.state == AllergenState.VERIFIED_FREE_FROM and self.verification_tier not in {
            VerificationTier.VERIFIED,
            VerificationTier.BRAND_ATTESTED,
            VerificationTier.RD_REVIEWED,
        }:
            raise ValueError("free-from claims require verified evidence")
        return self


class IngredientGraphNode(Contract):
    diet_compounds_jsonb: DietCompounds | None = None
    id: UUID
    name: Text
    description: str | None = None
    linked_fdc_generic_id: int | None = None


class IngredientEdge(Contract):
    parent_node_id: UUID | None
    child_node_id: UUID
    order_index: Annotated[int, Field(ge=0)]
    depth: Annotated[int, Field(ge=0)]
    estimated_pct_min: Percentage | None = None
    estimated_pct_max: Percentage | None = None
    is_sub_ingredient: bool

    @model_validator(mode="after")
    def check_edge(self) -> Self:
        if self.parent_node_id == self.child_node_id:
            raise ValueError("ingredient cannot contain itself")
        if (self.parent_node_id is not None) != self.is_sub_ingredient or (
            self.depth > 0
        ) != self.is_sub_ingredient:
            raise ValueError("root and sub-ingredient levels disagree")
        if self.estimated_pct_min is not None and self.estimated_pct_max is not None:
            if self.estimated_pct_min > self.estimated_pct_max:
                raise ValueError("invalid ingredient percentage range")
        return self


class FormulationSchema(Contract):
    id: UUID
    product_id: UUID
    version_num: Annotated[int, Field(gt=0)]
    effective_from: AwareDatetime
    effective_to: AwareDatetime | None = None
    is_current: bool
    diet_additive_flags_jsonb: DietAdditiveFlags | None = None
    ingredient_statement_raw: str | None = None
    nutrition_jsonb: NutritionProfile
    storage_profile_jsonb: StorageProfile
    packaging_hierarchy_jsonb: PackagingHierarchy
    license_tier: CleanLicense
    source_evidence_id: UUID | None = None
    fdc_nutrition_source: FdcNutritionSource | None = None
    content_hash: Text
    anomaly_flags: list[Text] = Field(default_factory=list)
    ingredient_nodes: list[IngredientGraphNode] = Field(default_factory=list)
    ingredient_edges: list[IngredientEdge] = Field(default_factory=list)
    allergen_assessments: list[AllergenAssessmentDTO] = Field(default_factory=list)

    def ingredient_ids(self, parent_node_id: UUID | None = None) -> list[str]:
        """Ordered string IDs for MagicMenu State.contains when consuming this composition."""
        edges = (e for e in self.ingredient_edges if e.parent_node_id == parent_node_id)
        return [str(e.child_node_id) for e in sorted(edges, key=lambda edge: edge.order_index)]

    @model_validator(mode="after")
    def check_snapshot(self) -> Self:
        if self.is_current != (self.effective_to is None):
            raise ValueError("only current formulations have an open interval")
        if self.effective_to is not None and self.effective_to < self.effective_from:
            raise ValueError("invalid formulation interval")
        codes = [row.allergen_code for row in self.allergen_assessments]
        if len(set(codes)) != len(codes):
            raise ValueError("duplicate allergen assessment")
        validate_graph(self.ingredient_nodes, self.ingredient_edges)
        return self


def validate_graph(nodes: list[IngredientGraphNode], edges: list[IngredientEdge]) -> None:
    from graphlib import CycleError, TopologicalSorter

    node_ids = {node.id for node in nodes}
    child_depths = {(e.child_node_id, e.depth) for e in edges}
    if len(nodes) != len(node_ids) or node_ids != {child for child, _ in child_depths}:
        raise ValueError("each ingredient needs one definition and at least one incoming edge")
    graph: TopologicalSorter[UUID] = TopologicalSorter()
    positions: set[tuple[UUID | None, int]] = set()
    links: set[tuple[UUID | None, UUID]] = set()
    for edge in edges:
        parent, child = edge.parent_node_id, edge.child_node_id
        if (parent, edge.order_index) in positions or (parent, child) in links:
            raise ValueError("duplicate ingredient or position under the same parent")
        positions.add((parent, edge.order_index))
        links.add((parent, child))
        if parent is not None:
            if (parent, edge.depth - 1) not in child_depths:
                raise ValueError("missing parent at preceding level")
            graph.add(child, parent)
    try:
        graph.prepare()
    except CycleError as error:
        raise ValueError("ingredient cycle") from error


class ProductIdentifierDTO(Contract):
    identifier_type: IdentifierType
    identifier_value: Text
    namespace: Text

    @model_validator(mode="after")
    def check_gtin(self) -> Self:
        length = {IdentifierType.GTIN_14: 14, IdentifierType.GTIN_12_UPC: 12}.get(
            self.identifier_type
        )
        if length and (
            len(self.identifier_value) != length
            or not self.identifier_value.isascii()
            or not self.identifier_value.isdigit()
        ):
            raise ValueError(f"expected {length} ASCII digits")
        return self


class IdentifiedProductCode(ProductIdentifierDTO):
    confidence: Confidence


class PriceEstimateDTO(Contract):
    channel: Channel
    pricing_uom: PricingUOM
    region_code: Text
    price_low: Money
    price_mid: Money
    price_high: Money
    normalized_unit_price_mid: Money
    normalized_uom: Text
    confidence_score: Confidence
    methodology_version: Text
    as_of_date: date
    drivers_jsonb: dict[str, JsonValue]

    @model_validator(mode="after")
    def check_range(self) -> Self:
        if not self.price_low <= self.price_mid <= self.price_high:
            raise ValueError("expected low <= mid <= high")
        return self


class RecallDTO(Contract):
    id: UUID
    recall_number: Text | None
    fda_event_id: Text | None = None
    classification: str | None
    status: str | None
    reason_for_recall: str | None
    report_date: date | None
    evidence_id: UUID


class BrandDTO(Contract):
    id: UUID
    canonical_name: Text
    normalized_aliases: list[str] = Field(default_factory=list)


PHValue = Annotated[float, Field(ge=0, le=14)]
NonnegativeMeasurement = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class PhysicalChemistry(Contract):
    evidence_id: UUID
    moisture_pct: Percentage | None = None
    water_activity_aw: Annotated[float, Field(ge=0, le=1)] | None = None
    ph_range: tuple[PHValue, PHValue] | None = None
    starch_amylose_pct: Percentage | None = None
    free_glutamate_mg_100g: NonnegativeMeasurement | None = None
    imp_mg_100g: NonnegativeMeasurement | None = None
    gmp_mg_100g: NonnegativeMeasurement | None = None
    fat_profile: dict[str, NonnegativeMeasurement] | None = None
    thermal_diffusivity_mm2_s: NonnegativeMeasurement | None = None

    @model_validator(mode="after")
    def ordered_ph(self) -> Self:
        if self.ph_range and self.ph_range[0] > self.ph_range[1]:
            raise ValueError("pH range must be ordered")
        return self


class ProductDataSheet(Contract):
    physical_chemistry: PhysicalChemistry | None = None
    id: UUID
    slug: Text
    item_domain: ItemDomain
    canonical_name: Text
    short_description: str | None = None
    brand: BrandDTO | None = None
    category_path: list[str] = Field(default_factory=list)
    gpc_code: str | None = None
    is_retail: bool
    is_foodservice: bool
    status: Text
    created_at: AwareDatetime
    updated_at: AwareDatetime
    identifiers: list[IdentifiedProductCode] = Field(default_factory=list)
    formulation: FormulationSchema | None = None
    evidence: list[EvidenceReference] = Field(default_factory=list)
    price_estimates: list[PriceEstimateDTO] = Field(default_factory=list)
    recalls: list[RecallDTO] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_references(self) -> Self:
        refs = {r.evidence_id for r in self.recalls}
        if self.physical_chemistry:
            refs.add(self.physical_chemistry.evidence_id)
        if self.formulation is not None:
            if self.formulation.product_id != self.id:
                raise ValueError("formulation belongs to a different product")
            if self.formulation.source_evidence_id is not None:
                refs.add(self.formulation.source_evidence_id)
            refs.update(a.evidence_id for a in self.formulation.allergen_assessments)
        if not refs.issubset({e.id for e in self.evidence}):
            raise ValueError("missing evidence reference")
        return self


class BatchResolveRequest(Contract):
    identifiers: Annotated[list[ProductIdentifierDTO], Field(min_length=1)]


class ResolveResult(Contract):
    identifier: ProductIdentifierDTO
    product_id: UUID | None  # null means unresolved


class BatchResolveResponse(Contract):
    results: list[ResolveResult]  # one per input, in order, including repeated identifiers


class ReviewDecisionCreate(Contract):
    entity_type: Text
    entity_id: UUID
    reviewer_id: Text
    reviewer_role: Text
    decision_status: ReviewStatus
    notes: str | None = None
