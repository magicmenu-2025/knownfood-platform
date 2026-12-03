"""Fictional KnownFood records for the local M3 compiler demonstration."""

from fastapi import FastAPI

from app.clients.knownfood import IngredientProfile, MockKnownFoodClient
from app.main import create_app
from openfood_schemas.product import AllergenState, NutritionPer100g
from scripts.seed_m2 import demo_client


def clinical_demo_client() -> MockKnownFoodClient:
    client = demo_client()
    # Per 100 g in the order below. All values are synthetic catalog fixtures.
    names = (
        "protein_g",
        "carbs_g",
        "fiber_g",
        "sodium_mg",
        "added_sugars_g",
        "saturated_fat_g",
        "potassium_mg",
        "phosphorus_mg",
    )
    values = {
        "chicken-thigh": (20, 0, 0, 70, 0, 2, 190, 105),
        "farro": (14, 73, 13, 5, 0, 0.4, 260, 175),
        "chicken-stock": (1, 1, 0, 320, 0, 0, 22, 8),
        "low-sodium-chicken-stock": (1, 1, 0, 60, 0, 0, 22, 8),
        "almonds": (21, 22, 13, 1, 0, 4, 700, 410),
        "pepitas": (30, 18, 7, 4, 0, 7, 650, 420),
        "orange-juice": (1, 10, 0.2, 2, 0, 0, 160, 10),
        "lemon-juice": (0.4, 7, 0.3, 1, 0, 0, 100, 8),
        "thyme": (5, 24, 14, 9, 0, 0.5, 600, 90),
    }
    for slug, row in values.items():
        uri = f"kf:concept:{slug}"
        concept = client.concepts[uri]
        nutrients = dict(zip(names, row, strict=True))
        concept.nutrition_per_100g = NutritionPer100g(
            calories=concept.nutrition_per_100g.calories, **nutrients
        )
        if slug != "almonds":
            concept.intrinsic_allergens.tree_nuts = AllergenState.free_from
        form = (
            "liquid"
            if slug.endswith(("juice", "stock"))
            else ("solid_protein" if slug == "chicken-thigh" else "solid")
        )
        client.profiles[uri] = IngredientProfile.model_validate(
            {
                "concept_uri": uri,
                "form": form,
                "upf_score": 2 if slug.endswith("stock") else 1,
                "additives": ["phosphate_additives"] if slug == "chicken-stock" else [],
                "cultural_laws": ["HALAL"],
                "glycemic_load_per_100g": 0 if slug == "chicken-thigh" else 1,
            }
        )
    return client


def demo_app() -> FastAPI:
    return create_app(knownfood=clinical_demo_client())
