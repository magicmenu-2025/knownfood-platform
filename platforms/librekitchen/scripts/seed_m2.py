import argparse
import asyncio
import os
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import ConceptClient, KnownFoodClient, MockKnownFoodClient
from app.config import Settings
from app.db.models import ApiKey, DagRevision, RecipeDag
from app.db.session import make_session_factory
from app.middleware.metering import issue_api_key, key_hash
from app.services.dag_models import DagInput, Graph
from app.services.dag_service import create_recipe
from openfood_schemas.product import IngredientConcept

SEED_VERSION = "1.0.0"
CITRUS = "citrus-thyme-reduction"
CHICKEN = "herb-roasted-chicken-farro-bowl"
RISOTTO = "wild-mushroom-risotto"
SEED_SLUGS = (CITRUS, CHICKEN, RISOTTO)


def ingredient(name: str, grams: float, **attributes: Any) -> dict[str, Any]:
    return {
        "node_id": name,
        "type": "INGREDIENT",
        "concept_uri": f"kf:concept:{name}",
        "quantity": grams,
        "si_unit": "g",
        **attributes,
    }


def process(name: str, capability: str, operation: str, **attributes: Any) -> dict[str, Any]:
    return {
        "node_id": name,
        "type": "PROCESS",
        "hardware_capability": capability,
        "operation": operation,
        **attributes,
    }


def serves(**attributes: Any) -> dict[str, Any]:
    return {
        "node_id": "serve",
        "type": "CONSUMPTION",
        "servings": 4,
        "service_mode": "IMMEDIATE",
    } | attributes


def precedes(origin: str, target: str) -> dict[str, str]:
    return {"from_node_id": origin, "to_node_id": target, "type": "PRECEDES"}


def substitute(alternative: str, original: str, notes: str) -> dict[str, Any]:
    return {
        "from_node_id": alternative,
        "to_node_id": original,
        "type": "SUBSTITUTE",
        "quantity_multiplier": 1,
        "notes": notes,
    }


def citrus_graph() -> Graph:
    return Graph.model_validate(
        {
            "nodes": [
                ingredient("orange-juice", 300),
                ingredient("lemon-juice", 60),
                ingredient("thyme", 4),
                process("reduce", "INDUCTION", "COOK", yield_factor=0.5),
                serves(),
            ],
            "edges": [
                precedes("orange-juice", "reduce"),
                precedes("lemon-juice", "reduce"),
                precedes("thyme", "reduce"),
                precedes("reduce", "serve"),
            ],
        }
    )


def chicken_graph(citrus: DagRevision) -> Graph:
    return Graph.model_validate(
        {
            "nodes": [
                ingredient("chicken-thigh", 700),
                ingredient("farro", 240),
                ingredient("chicken-stock", 650),
                ingredient("low-sodium-chicken-stock", 650),
                ingredient("almonds", 40),
                ingredient("pepitas", 40),
                {
                    "node_id": "citrus-reduction",
                    "type": "SUB_RECIPE",
                    "recipe_uri": f"lk:dag:{CITRUS}",
                    "recipe_version": citrus.semver,
                    "recipe_content_hash_sha256": citrus.content_hash_sha256,
                    "servings": 2,
                },
                process(
                    "roast",
                    "DRY_HEAT",
                    "COOK",
                    yield_factor=0.8,
                    exit_criteria={"min_internal_temp_c": 74},
                ),
                process("simmer", "INDUCTION", "COOK"),
                process("assemble", "MANUAL_PREP", "PORTION"),
                serves(
                    service_mode="CHILL_AND_REHEAT",
                    hardware_capability="MICROWAVE",
                    exit_criteria={"min_internal_temp_c": 74},
                ),
            ],
            "edges": [
                precedes("chicken-thigh", "roast"),
                precedes("farro", "simmer"),
                precedes("chicken-stock", "simmer"),
                precedes("roast", "assemble"),
                precedes("simmer", "assemble"),
                precedes("almonds", "assemble"),
                precedes("citrus-reduction", "assemble"),
                precedes("assemble", "serve"),
                substitute("low-sodium-chicken-stock", "chicken-stock", "Use low-sodium stock."),
                substitute(
                    "pepitas",
                    "almonds",
                    "For a nut-free topping, use pepitas with verified cross-contact status.",
                ),
            ],
        }
    )


def risotto_graph() -> Graph:
    return Graph.model_validate(
        {
            "nodes": [
                ingredient("wild-mushrooms", 350),
                ingredient("arborio-rice", 300),
                ingredient("vegetable-broth", 1050, required_certifications=["gluten-free"]),
                ingredient("cream", 100),
                ingredient("oat-cream", 100, required_certifications=["gluten-free"]),
                process("saute", "INDUCTION", "COOK", yield_factor=0.7),
                process("simmer", "INDUCTION", "COOK", yield_factor=0.85),
                serves(),
            ],
            "edges": [
                precedes("wild-mushrooms", "saute"),
                precedes("saute", "simmer"),
                precedes("arborio-rice", "simmer"),
                precedes("vegetable-broth", "simmer"),
                precedes("cream", "simmer"),
                precedes("simmer", "serve"),
                substitute("oat-cream", "cream", "Use certified gluten-free oat cream."),
            ],
        }
    )


def demo_client() -> MockKnownFoodClient:
    # Fictional catalog records exercise the seed data in an isolated local environment.
    demo_data = {
        "orange-juice": (45, {}),
        "lemon-juice": (22, {}),
        "thyme": (101, {}),
        "chicken-thigh": (177, {}),
        "farro": (340, {"gluten": "CONTAINS", "wheat": "CONTAINS"}),
        "chicken-stock": (7, {}),
        "low-sodium-chicken-stock": (7, {}),
        "almonds": (579, {"tree_nuts": "CONTAINS"}),
        "pepitas": (559, {"tree_nuts": "FREE_FROM"}),
        "wild-mushrooms": (22, {}),
        "arborio-rice": (360, {}),
        "vegetable-broth": (5, {"gluten": "UNKNOWN"}),
        "cream": (340, {"milk": "CONTAINS"}),
        "oat-cream": (120, {"gluten": "UNKNOWN"}),
    }
    concepts = {}
    for index, (slug, (calories, allergens)) in enumerate(demo_data.items(), start=1):
        uri = f"kf:concept:{slug}"
        concepts[uri] = IngredientConcept.model_validate(
            {
                "type": "INGREDIENT_CONCEPT",
                "concept_uri": uri,
                "name": slug,
                "foodon_iri": "https://purl.obolibrary.org/obo/FOODON_00000000",
                "usda_fdc_id": index,
                "si_base_unit": "g",
                "density_g_per_ml": None,
                "botanical_plant_species_id": None,
                "is_fsma_204_ftl_covered": False,
                "intrinsic_allergens": allergens,
                "nutrition_per_100g": {"calories": calories},
            }
        )
    return MockKnownFoodClient(concepts)


async def recipes_present(db: AsyncSession) -> bool:
    existing = (
        await db.execute(
            select(RecipeDag.slug, DagRevision.semver)
            .join(DagRevision, RecipeDag.id == DagRevision.dag_id)
            .where(RecipeDag.slug.in_(SEED_SLUGS), DagRevision.semver == SEED_VERSION)
        )
    ).all()
    if existing and len(existing) != len(SEED_SLUGS):
        raise SystemExit("Seed slugs are partially present. Inspect them before seeding.")
    return bool(existing)


async def create_seed_recipes(db: AsyncSession, client: ConceptClient, owner_id: UUID) -> None:
    _, citrus = await create_recipe(
        db,
        client,
        DagInput(
            slug=CITRUS,
            title="Citrus-thyme reduction",
            base_servings=4,
            graph=citrus_graph(),
        ),
        owner_id,
    )
    await create_recipe(
        db,
        client,
        DagInput(
            slug=CHICKEN,
            title="Herb-roasted chicken farro bowl",
            description="Low-sodium stock and pepita swaps with microwave reheating.",
            base_servings=4,
            graph=chicken_graph(citrus),
        ),
        owner_id,
    )
    await create_recipe(
        db,
        client,
        DagInput(
            slug=RISOTTO,
            title="Wild mushroom risotto",
            description="Specifies certified gluten-free broth and an oat cream swap.",
            base_servings=4,
            graph=risotto_graph(),
        ),
        owner_id,
    )


async def seed(settings: Settings, demo: bool, existing_token: str | None) -> None:
    sessions = make_session_factory(settings)
    api_key = settings.knownfood_api_key
    upstream = KnownFoodClient(
        settings.knownfood_api_url,
        api_key.get_secret_value() if api_key else None,
        settings.knownfood_concept_path,
    )
    client = demo_client() if demo else upstream
    new_token = None

    try:
        async with sessions.begin() as db:
            if await recipes_present(db):
                print("Milestone 2 recipes already seeded.")
                return
            if existing_token:
                key = await db.scalar(
                    select(ApiKey).where(
                        ApiKey.key_hash == key_hash(existing_token), ApiKey.is_active
                    )
                )
                if key is None:
                    raise SystemExit("LIBREKITCHEN_SEED_API_KEY is invalid or inactive.")
            else:
                key, new_token = await issue_api_key(db, settings, "Milestone 2 recipe maintainer")

            await create_seed_recipes(db, client, key.id)
        for slug in SEED_SLUGS:
            print(f"lk:dag:{slug}@{SEED_VERSION}")
        if new_token is not None:
            print(f"Seed maintainer X-API-Key: {new_token}")
    finally:
        await upstream.aclose()
        await sessions.kw["bind"].dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Milestone 2 recipe commons.")
    parser.add_argument(
        "--demo-concepts", action="store_true", help="Use fictional catalog records."
    )
    args = parser.parse_args()
    asyncio.run(seed(Settings(), args.demo_concepts, os.environ.get("LIBREKITCHEN_SEED_API_KEY")))


if __name__ == "__main__":
    main()
