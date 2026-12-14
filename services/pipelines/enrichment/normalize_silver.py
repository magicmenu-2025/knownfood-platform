import re
from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Text, cast, func, insert, literal, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from packages.core.enums import AllergenCode, IdentifierType, ItemDomain, LicenseTier, PricingUOM
from packages.core.models import EvidenceArtifact
from packages.core.models.base import JSONDict
from packages.core.parsers.allergen_engine import assess_allergens
from packages.core.parsers.nutrition_validator import validate_nutrition
from packages.core.parsers.pack_size import PackSize, parse_pack_size
from packages.core.parsers.storage_classifier import classify_storage
from packages.core.schemas.catalog import AllergenAssessmentDTO, ProductIdentifierDTO
from packages.core.schemas.profiles import (
    Nutrients,
    NutritionProfile,
    PackagingHierarchy,
    Serving,
    StorageProfile,
)
from services.pipelines.connectors.source import Bronze


@dataclass
class RawProduct:
    name: str
    brand: str | None
    identifiers: list[ProductIdentifierDTO]
    category: str
    retail: bool
    foodservice: bool
    evidence: Bronze
    excerpt: JSONDict
    pack: str = ""
    storage: str | None = None
    ingredients: str | None = None
    allergens: dict[AllergenCode, str | None] = field(default_factory=dict)
    serving: Serving | None = None
    servings_per_inner: float | None = None
    servings_per_case: float | None = None
    serving_mass_g: float | None = None
    per_serving: Nutrients = field(default_factory=Nutrients)
    per_100g: Nutrients = field(default_factory=Nutrients)
    item_domain: ItemDomain | None = None
    pricing_uom: PricingUOM | None = None
    description: str | None = None
    brand_aliases: list[str] = field(default_factory=list)
    source_anomalies: list[str] = field(default_factory=list)


@dataclass
class Ingredient:
    name: str
    children: list["Ingredient"] = field(default_factory=list)


def ingredient_tree(text: str) -> list[Ingredient]:
    """Parse balanced nested label lists, retaining source order and unmatched text."""
    text = re.split(
        r"\b(?:contains\s*:|may contain|processed on|manufactured in)\b|\bcontains\s*:",
        text,
        maxsplit=1,
        flags=re.I,
    )[0]
    text = re.sub(r"^\s*ingredients\s*:\s*", "", text, flags=re.I).strip(" .")
    if text.count("(") != text.count(")") or len(text) > 20000:
        return [Ingredient(text)] if text else []
    root: list[Ingredient] = []
    levels = [root]
    name = ""

    def add() -> None:
        nonlocal name
        if name.strip():
            levels[-1].append(Ingredient(name.strip()))
        name = ""

    for char in text:
        if char == "(":
            add()
            if not levels[-1] or len(levels) >= 50:
                return [Ingredient(text)]
            levels.append(levels[-1][-1].children)
        elif char == ")":
            add()
            if len(levels) == 1:
                return [Ingredient(text)]
            levels.pop()
        elif char in ",;":
            add()
        else:
            name += char
    add()
    return root


def evidence_for(db: Session, bronze: Bronze, excerpt: JSONDict) -> UUID:
    if bronze.license_tier == LicenseTier.ODBL_SHARE_ALIKE_ISOLATED:
        raise ValueError("ODbL records cannot enter the canonical pipeline")
    existing = db.scalar(
        select(EvidenceArtifact.id).where(
            EvidenceArtifact.source_system == bronze.source_system,
            EvidenceArtifact.source_url == bronze.source_url,
            EvidenceArtifact.checksum == bronze.checksum,
            EvidenceArtifact.license_tier == bronze.license_tier,
            func.md5(cast(EvidenceArtifact.raw_excerpt_jsonb, Text))
            == func.md5(cast(literal(excerpt, type_=JSONB), Text)),
            EvidenceArtifact.raw_excerpt_jsonb == excerpt,
        )
    )
    if existing is not None:
        return existing
    row = EvidenceArtifact(
        source_system=bronze.source_system,
        source_url=bronze.source_url,
        s3_raw_key=bronze.key,
        checksum=bronze.checksum,
        license_tier=bronze.license_tier,
        retrieved_at=bronze.retrieved_at,
        raw_excerpt_jsonb=excerpt,
    )
    db.add(row)
    db.flush()
    return row.id


@dataclass
class Silver:
    source: RawProduct
    evidence_id: UUID
    pack: PackSize
    packaging: PackagingHierarchy
    storage: StorageProfile
    nutrition: NutritionProfile
    domain: ItemDomain
    ingredients: list[Ingredient]
    assessments: list[AllergenAssessmentDTO]


def normalize_silver(db: Session, raw: RawProduct) -> Silver:
    evidence = evidence_for(db, raw.evidence, raw.excerpt)
    pack = parse_pack_size(raw.pack, raw.pricing_uom)
    storage, domain = classify_storage(raw.storage)
    nutrition = validate_nutrition(
        raw.serving, raw.per_serving, raw.per_100g, serving_mass_g=raw.serving_mass_g
    )
    nutrition.anomaly_flags.extend(raw.source_anomalies)
    domain = raw.item_domain or domain or ItemDomain.FOOD
    edible = domain in {ItemDomain.FOOD, ItemDomain.BEVERAGE, ItemDomain.SUPPLEMENT}
    return Silver(
        raw,
        evidence,
        pack,
        pack.hierarchy(raw.serving, raw.servings_per_inner, raw.servings_per_case),
        storage,
        nutrition,
        domain,
        ingredient_tree(raw.ingredients or "") if edible else [],
        assess_allergens(evidence, raw.ingredients or "", raw.allergens) if edible else [],
    )


def add_composition(
    db: Session,
    formulation_id: UUID,
    ingredients: list[Ingredient],
    parent: UUID | None = None,
    depth: int = 0,
) -> None:
    from packages.core.models import (
        CanonicalProduct,
        FormulationIngredientEdge,
        IngredientNode,
        ProductIdentifier,
    )

    for index, part in enumerate(ingredients):
        generic_ids = db.scalars(
            select(ProductIdentifier.identifier_value)
            .join(CanonicalProduct, CanonicalProduct.id == ProductIdentifier.product_id)
            .where(
                ProductIdentifier.identifier_type == IdentifierType.USDA_FDC_ID,
                CanonicalProduct.brand_id.is_(None),
                ~CanonicalProduct.is_retail,
                ~CanonicalProduct.is_foodservice,
                func.lower(CanonicalProduct.canonical_name) == part.name.casefold(),
            )
            .distinct()
            .limit(2)
        ).all()
        linked = (
            int(generic_ids[0]) if len(generic_ids) == 1 and generic_ids[0].isdecimal() else None
        )
        node = IngredientNode(name=part.name, linked_fdc_generic_id=linked)
        db.add(node)
        db.flush()
        db.add(
            FormulationIngredientEdge(
                formulation_id=formulation_id,
                parent_node_id=parent,
                child_node_id=node.id,
                order_index=index,
                depth=depth,
                is_sub_ingredient=parent is not None,
            )
        )
        db.flush()
        add_composition(db, formulation_id, part.children, node.id, depth + 1)


def add_assessments(
    db: Session, formulation_id: UUID, assessments: list[AllergenAssessmentDTO]
) -> None:
    from packages.core.models import AllergenAssessment

    if assessments:
        db.execute(
            insert(AllergenAssessment),
            [
                dict(
                    formulation_id=formulation_id,
                    **row.model_dump(exclude={"confidence_score"}),
                    confidence_score=Decimal(str(row.confidence_score)),
                )
                for row in assessments
            ],
        )
