"""Refresh derived facets on current formulations in restartable, bounded batches."""

import os
from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from packages.core.diets.additive_origin_classifier import RULE_VERSION, classify_additives
from packages.core.diets.glp1_scorer import DV, ScoreInput, score_glp1
from packages.core.models import (
    CanonicalProduct,
    FormulationIngredientEdge,
    IngredientNode,
    ProductFormulation,
)
from packages.core.schemas.diets import DietAdditiveFlags
from packages.core.schemas.profiles import NutritionProfile


def derive_facets(row: ProductFormulation, names: list[str], edible: bool) -> DietAdditiveFlags:
    if not edible:
        return DietAdditiveFlags()
    flags = classify_additives(row.ingredient_statement_raw, names)
    profile = NutritionProfile.model_validate(row.nutrition_jsonb)
    serving = profile.per_serving
    values = serving.model_dump()
    micros = {name: values.get(name) for name in DV}
    if serving.vitamin_d_mcg is not None:
        micros["vitamin_d_iu"] = 40 * serving.vitamin_d_mcg
    marker_flags = [
        flags.has_hfcs,
        flags.has_trans_fat,
        flags.has_artificial_dye,
        flags.has_artificial_sweetener,
        flags.has_synthetic_preservative,
    ]
    score = score_glp1(
        ScoreInput(
            kcal=serving.calories,
            protein_g=serving.protein_g,
            fat_g=serving.fat_g,
            total_fiber_g=serving.fiber_g,
            micronutrients=micros,
            energy_density_kcal_per_g=None
            if profile.per_100g.calories is None
            else profile.per_100g.calories / 100,
            upf_marker_present=None if None in marker_flags else any(marker_flags),
        )
    )
    flags.glp1_compatibility_score = score.composite_score
    flags.glp1_subscores = score.subscores
    return flags


def backfill(db: Session, batch_size: int | None = None) -> int:
    size = int(os.getenv("INGEST_BATCH_SIZE", "1000")) if batch_size is None else batch_size
    if not 1 <= size <= 2500:
        raise ValueError("INGEST_BATCH_SIZE must be between 1 and 2500")
    last_id: UUID | None = None
    total = 0
    while True:
        with db.begin():
            query = (
                select(ProductFormulation, CanonicalProduct.item_domain)
                .join(CanonicalProduct, CanonicalProduct.id == ProductFormulation.product_id)
                .where(
                    ProductFormulation.is_current,
                    ProductFormulation.diet_additive_flags_jsonb[
                        "rule_version"
                    ].astext.is_distinct_from(RULE_VERSION),
                )
                .order_by(ProductFormulation.id)
                .limit(size)
                .with_for_update(of=ProductFormulation)
            )
            if last_id is not None:
                query = query.where(ProductFormulation.id > last_id)
            batch = db.execute(query).all()
            if not batch:
                return total
            ids = [row.id for row, _ in batch]
            names: dict[UUID, list[str]] = defaultdict(list)
            # Every nested ingredient occurs as a child edge. Shared nodes count once.
            edges = (
                select(FormulationIngredientEdge.formulation_id, IngredientNode.name)
                .join(IngredientNode, IngredientNode.id == FormulationIngredientEdge.child_node_id)
                .where(FormulationIngredientEdge.formulation_id.in_(ids))
                .distinct()
            )
            for formulation_id, name in db.execute(edges):
                names[formulation_id].append(name)
            for row, domain in batch:
                flags = derive_facets(row, names[row.id], not domain.value.startswith("non_food"))
                row.diet_additive_flags_jsonb = flags.model_dump()
            last_id = ids[-1]
            total += len(batch)
