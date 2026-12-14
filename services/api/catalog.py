from collections.abc import Iterable
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from packages.core.models import (
    AllergenAssessment,
    Brand,
    CanonicalProduct,
    EvidenceArtifact,
    FormulationIngredientEdge,
    IngredientNode,
    PriceEstimate,
    ProductFormulation,
    ProductIdentifier,
    RecallEvent,
    RecallProduct,
)
from packages.core.parsers.fdc_nutrition import source_nutrients
from packages.core.schemas import FormulationSchema, ProductDataSheet
from packages.core.schemas.catalog import (
    AllergenAssessmentDTO,
    BrandDTO,
    EvidenceReference,
    FdcNutritionSource,
    IdentifiedProductCode,
    IngredientEdge,
    IngredientGraphNode,
    NutrientLocator,
    PhysicalChemistry,
    PriceEstimateDTO,
    RecallDTO,
)


def find_product(db: Session, key: str, *, lock: bool = False) -> CanonicalProduct:
    term = CanonicalProduct.slug == key
    try:
        term = (CanonicalProduct.id == UUID(key)) | term
    except ValueError:
        pass
    query = select(CanonicalProduct).where(term, CanonicalProduct.status == "active")
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise HTTPException(404, "Product not found")
    return row


def current_form(db: Session, product_id: UUID) -> ProductFormulation | None:
    return db.scalar(
        select(ProductFormulation).where(
            ProductFormulation.product_id == product_id, ProductFormulation.is_current
        )
    )


def evidence(db: Session, refs: Iterable[UUID]) -> list[EvidenceReference]:
    return [
        EvidenceReference.model_validate(row)
        for row in db.scalars(
            select(EvidenceArtifact)
            .where(EvidenceArtifact.id.in_(list(set(refs))))
            .order_by(EvidenceArtifact.id)
        )
    ]


def graph_edges(db: Session, formulation_id: UUID) -> list[FormulationIngredientEdge]:
    edge = FormulationIngredientEdge
    tree = (
        select(edge.id, edge.child_node_id)
        .where(edge.formulation_id == formulation_id, edge.parent_node_id.is_(None))
        .cte(recursive=True)
    )
    tree = tree.union(
        select(edge.id, edge.child_node_id)
        .join(tree, edge.parent_node_id == tree.c.child_node_id)
        .where(edge.formulation_id == formulation_id)
    )
    return list(
        db.scalars(
            select(edge)
            .join(tree, edge.id == tree.c.id)
            .order_by(edge.depth, edge.parent_node_id, edge.order_index)
        )
    )


def fdc_nutrition_source(db: Session, form: ProductFormulation) -> FdcNutritionSource | None:
    artifact = (
        db.get(EvidenceArtifact, form.source_evidence_id) if form.source_evidence_id else None
    )
    if artifact is None or artifact.source_system != "usda_fdc":
        return None
    row = artifact.raw_excerpt_jsonb
    fdc_id = row.get("fdcId")
    if not isinstance(fdc_id, int) or fdc_id <= 0:
        return None
    fields = {
        f"{basis}.{key}": NutrientLocator(field=field, derivation=derivation)
        for basis, key, value, field, derivation in source_nutrients(row)
        if form.nutrition_jsonb.get(basis, {}).get(key) == value
    }
    return FdcNutritionSource(
        fdc_id=fdc_id,
        record_url=f"https://fdc.nal.usda.gov/portal-data/external/{fdc_id}",
        published=row.get("publicationDate"),
        modified=row.get("modifiedDate"),
        evidence_id=artifact.id,
        retrieved_at=artifact.retrieved_at,
        checksum=artifact.checksum,
        fields=fields,
    )


def formulation_dto(db: Session, row: ProductFormulation) -> FormulationSchema:
    edges = graph_edges(db, row.id)
    nodes = list(
        db.scalars(
            select(IngredientNode)
            .where(IngredientNode.id.in_({edge.child_node_id for edge in edges}))
            .order_by(IngredientNode.id)
        )
    )
    assessments = db.scalars(
        select(AllergenAssessment)
        .where(AllergenAssessment.formulation_id == row.id)
        .order_by(AllergenAssessment.allergen_code)
    )
    return FormulationSchema(
        id=row.id,
        product_id=row.product_id,
        version_num=row.version_num,
        effective_from=row.effective_from,
        effective_to=row.effective_to,
        is_current=row.is_current,
        diet_additive_flags_jsonb=row.diet_additive_flags_jsonb,
        ingredient_statement_raw=row.ingredient_statement_raw,
        nutrition_jsonb=row.nutrition_jsonb,
        packaging_hierarchy_jsonb=row.packaging_hierarchy_jsonb,
        storage_profile_jsonb=row.storage_profile_jsonb,
        license_tier=row.license_tier,
        content_hash=row.content_hash,
        source_evidence_id=row.source_evidence_id,
        fdc_nutrition_source=fdc_nutrition_source(db, row),
        anomaly_flags=row.anomaly_flags,
        ingredient_edges=[IngredientEdge.model_validate(e) for e in edges],
        ingredient_nodes=[IngredientGraphNode.model_validate(n) for n in nodes],
        allergen_assessments=[AllergenAssessmentDTO.model_validate(a) for a in assessments],
    )


def product_sheet(db: Session, product: CanonicalProduct) -> ProductDataSheet:
    row = current_form(db, product.id)
    form = formulation_dto(db, row) if row else None
    brand = db.get(Brand, product.brand_id) if product.brand_id else None
    recalls = [
        RecallDTO.model_validate(r)
        for r in db.scalars(
            select(RecallEvent)
            .join(RecallProduct, RecallProduct.recall_id == RecallEvent.id)
            .where(RecallProduct.product_id == product.id)
        )
    ]
    refs = [r.evidence_id for r in recalls]
    if form is not None:
        if form.source_evidence_id is not None:
            refs.append(form.source_evidence_id)
        refs.extend(a.evidence_id for a in form.allergen_assessments)
    prices = db.scalars(
        select(PriceEstimate)
        .where(PriceEstimate.product_id == product.id)
        .distinct(PriceEstimate.channel, PriceEstimate.region_code, PriceEstimate.pricing_uom)
        .order_by(
            PriceEstimate.channel,
            PriceEstimate.region_code,
            PriceEstimate.pricing_uom,
            PriceEstimate.as_of_date.desc(),
            PriceEstimate.recorded_at.desc(),
            PriceEstimate.id.desc(),
        )
    )
    identifiers = db.scalars(
        select(ProductIdentifier)
        .where(ProductIdentifier.product_id == product.id)
        .order_by(ProductIdentifier.identifier_type, ProductIdentifier.identifier_value)
    )
    chemistry = None
    if form and form.source_evidence_id:
        artifact = db.get(EvidenceArtifact, form.source_evidence_id)
        if (
            artifact
            and artifact.source_system == "usda_fdc"
            and artifact.license_tier == "PUBLIC_DOMAIN_US_GOV"
        ):
            raw = artifact.raw_excerpt_jsonb
            if raw.get("dataType") in {"Foundation", "SR Legacy"}:
                grams: dict[int, float] = {}
                for fact in raw.get("foodNutrients") or []:
                    nutrient = fact.get("nutrient") or {}
                    amount = fact.get("amount")
                    if (
                        str(nutrient.get("unitName")).lower() == "g"
                        and type(amount) in {float, int}
                        and 0 <= amount <= 100
                        and nutrient.get("id") in {1051, 1004, 1258, 1292, 1293}
                    ):
                        grams[nutrient["id"]] = amount
                fats = {
                    label: grams[code]
                    for code, label in [
                        (1004, "total_g_100g"),
                        (1258, "saturated_g_100g"),
                        (1292, "monounsaturated_g_100g"),
                        (1293, "polyunsaturated_g_100g"),
                    ]
                    if code in grams
                }
                if grams:
                    chemistry = PhysicalChemistry(
                        evidence_id=artifact.id,
                        moisture_pct=grams.get(1051),
                        fat_profile=fats or None,
                    )
    return ProductDataSheet(
        physical_chemistry=chemistry,
        id=product.id,
        slug=product.slug,
        item_domain=product.item_domain,
        canonical_name=product.canonical_name,
        short_description=product.short_description,
        brand=BrandDTO.model_validate(brand) if brand else None,
        category_path=product.category_path,
        gpc_code=product.gpc_code,
        is_retail=product.is_retail,
        is_foodservice=product.is_foodservice,
        status=product.status,
        created_at=product.created_at,
        updated_at=product.updated_at,
        formulation=form,
        evidence=evidence(db, refs),
        recalls=recalls,
        identifiers=[IdentifiedProductCode.model_validate(i) for i in identifiers],
        price_estimates=[PriceEstimateDTO.model_validate(p) for p in prices],
    )
