"""Seed an inspected, three-order run using the synthetic KnownFood registry."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4, uuid5

from fastapi import FastAPI
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import MockKnownFoodClient
from app.config import Settings
from app.db.models import ApiKey, DagRevision, FoodPersona, Json, KitchenTwin, RecipeDag, RunGraph
from app.db.session import make_session_factory
from app.main import create_app
from app.middleware.metering import issue_api_key, key_hash
from app.services.capabilities import Order, TwinInput
from app.services.constraint_merger import Rules, compile_constraints
from app.services.diet_service import activated_diets
from app.services.run_merger import compile_run
from app.services.token_service import issue_scope
from openfood_schemas.offer import SupplierOfferV1
from openfood_schemas.product import AllergenState
from scripts.demo_m3 import clinical_demo_client
from scripts.seed_m2 import CHICKEN, RISOTTO, create_seed_recipes, recipes_present
from scripts.seed_m3_diets import seed_diets

TWIN_NAME = "South Denver Shared Cloud Kitchen #1"
LOT = "LOT-2026-1201-GF"


def demo_registry() -> MockKnownFoodClient:
    client = clinical_demo_client()
    for slug in ("wild-mushrooms", "arborio-rice", "vegetable-broth", "cream", "oat-cream"):
        c = client.concepts["kf:concept:" + slug]
        c.intrinsic_allergens.gluten = AllergenState.free_from
        c.intrinsic_allergens.milk = (
            AllergenState.contains if slug == "cream" else AllergenState.free_from
        )
    for i, (channel, minutes, units, size) in enumerate(
        (("BROADLINE_WHOLESALE", 2880, 6, 2400), ("RETAIL_SINGLE_UNIT", 60, 1, 100))
    ):
        retail = i == 1
        client.offers.append(
            SupplierOfferV1.model_validate(
                {
                    "offer_id": str(UUID(int=i + 1)),
                    "channel_type": channel,
                    "product_sku_uri": "kf:sku:certified-oat-cream",
                    "ingredient_concept_uri": "kf:concept:oat-cream",
                    "seller": {
                        "seller_id": "south-denver-specialty" if retail else "broadline",
                        "seller_type": "RETAILER" if retail else "DISTRIBUTOR",
                    },
                    "fulfillment_carrier": {
                        "fulfillment_carrier_id": "denver-cold-courier",
                        "fulfillment_mode": "DELIVERY",
                        "cold_chain_capability": "REFRIGERATED",
                        "delivery_fee_cents": 1200,
                    },
                    "pack_spec": {"si_unit": "g", "quantity_per_unit": size, "moq_units": units},
                    "pricing": {
                        "currency": "USD",
                        "unit_price_cents": 400,
                        "normalized_price_per_si_unit_cents": 400 / size,
                    },
                    "availability": {
                        "lead_time_minutes": minutes,
                        "available_units": 100,
                        "geo": {"country_code": "US", "region_codes": ["US-CO"]},
                    },
                    "safety_and_quality": {
                        "allergen_states": {"gluten": "FREE_FROM", "milk": "FREE_FROM"},
                        "certifications": [{"code": "gluten-free", "issuer": "Demo registry"}],
                        "verification_tier": 3,
                        "storage_temperature_max_c": 5,
                    },
                    "traceability_preview": {
                        "traceability_lot_code": LOT,
                        "tlc_source_uri": "urn:demo:denver-specialty",
                    },
                }
            )
        )
    return client


def topology(client: MockKnownFoodClient) -> TwinInput:
    equipment = []
    for zone in ("station-b", "zone-a"):
        for name, caps in (
            ("combi-oven", ["DRY_HEAT", "COMBI_HEAT", "STEAM"]),
            ("induction", ["INDUCTION"]),
            ("prep", ["MANUAL_PREP"]),
            ("microwave", ["MICROWAVE"]),
        ):
            equipment.append(
                {
                    "station_id": zone + "-" + name,
                    "zone_id": zone,
                    "capabilities": caps,
                    "capacity": 2,
                    "max_batch_mass_g": 5000,
                }
            )
    lots = []
    for uri, c in client.concepts.items():
        if uri == "kf:concept:oat-cream":
            continue
        p = client.profiles.get(uri)
        lots.append(
            {
                "lot_id": uri.split(":")[-1],
                "concept_uri": uri,
                "unit_si": "g",
                "quantity_si": 50000,
                "certified_free_from": [
                    a for a, s in c.intrinsic_allergens.model_dump().items() if s == "FREE_FROM"
                ],
                "certifications": ["gluten-free"]
                if c.intrinsic_allergens.gluten == "FREE_FROM"
                else [],
                "additives": p.additives if p else None,
                "upf_score": p.upf_score if p else None,
            }
        )
    return TwinInput.model_validate(
        {
            "name": TWIN_NAME,
            "kitchen_type": "SHARED_CLOUD_KITCHEN",
            "gln": "0614141000012",
            "geo": {
                "time_zone": "America/Denver",
                "corridor": "south-denver",
                "country_code": "US",
                "region_code": "US-CO",
                "postal_code": "80210",
            },
            "zones": [
                {"zone_id": "station-b", "name": "Low-Sodium Station B"},
                {
                    "zone_id": "zone-a",
                    "name": "Certified Allergen-Free Zone A",
                    "allergen_isolated": True,
                    "certified_free_from": ["gluten", "milk"],
                },
            ],
            "equipment": equipment,
            "inventory": lots,
        }
    )


async def sample_orders(
    db: AsyncSession, owner: UUID, signing_key: bytes, due: datetime
) -> list[Order]:
    orders = []
    for label, slug, links, safety in (
        ("A", CHICKEN, [], {}),
        (
            "B",
            CHICKEN,
            ["lk:diet:fimc-diabetic-friendly", "lk:diet:fimc-heart-healthy"],
            {"per_meal_nutrient_envelope": {"sodium_mg": {"maximum": 400}}},
        ),
        (
            "C",
            RISOTTO,
            [],
            {
                "allergies": [
                    {"allergen": a, "cross_contact_zero": True} for a in ("gluten", "milk")
                ]
            },
        ),
    ):
        rules = Rules.model_validate(safety)
        diets = await activated_diets(db, links)
        person = FoodPersona(
            owner_subject_id=owner,
            display_name="Demo " + label,
            safety_boundaries_jsonb=rules.model_dump(mode="json", exclude_none=True),
            linked_diet_uris_jsonb=[d.canonical_uri for d in diets],
            flourishing_goals_jsonb=[],
            cultural_household_jsonb={"dietary_laws": []},
            fhir_nutrition_order_refs_jsonb=[],
        )
        db.add(person)
        await db.flush()
        token, _ = issue_scope(
            db, person.id, compile_constraints(rules, diets, [], []), signing_key, 900, str(owner)
        )
        revision = await db.scalar(
            select(DagRevision.id)
            .join(RecipeDag, RecipeDag.id == DagRevision.dag_id)
            .where(RecipeDag.slug == slug, DagRevision.semver == "1.0.0")
        )
        data: Json = {"order_id": label, "token": token, "dag_revision_id": revision}
        if label == "C":
            data.update(
                lead_time_budget_minutes=90,
                reservation={
                    "reservation_ref": "JIT-" + uuid4().hex,
                    "party_size": 1,
                    "due_at": due,
                    "pricing_model": "ZERO_GUEST_FEE",
                },
            )
        orders.append(Order.model_validate(data))
    return orders


def demo_app() -> FastAPI:
    return create_app(knownfood=demo_registry())


async def seed_ops(settings: Settings) -> None:
    secret = settings.scoped_token_secret
    if not secret or len(secret.get_secret_value().encode()) < 32:
        raise SystemExit("Set SCOPED_TOKEN_SECRET to the API worker signing key (32+ bytes).")
    factory = make_session_factory(settings)
    raw = os.getenv("LIBREKITCHEN_SEED_API_KEY")
    try:
        async with factory.begin() as db:
            await db.execute(text("SELECT pg_advisory_xact_lock(30200, 40)"))
            if raw:
                actor = await db.scalar(
                    select(ApiKey).where(ApiKey.key_hash == key_hash(raw), ApiKey.is_active)
                )
                if not actor:
                    raise SystemExit("Invalid seed API key")
            else:
                existing = await db.scalar(
                    select(KitchenTwin)
                    .where(
                        KitchenTwin.name == TWIN_NAME,
                        KitchenTwin.kitchen_type == "SHARED_CLOUD_KITCHEN",
                    )
                    .join(ApiKey, ApiKey.id == KitchenTwin.owner_id)
                    .where(ApiKey.owner_name == "M4 sample kitchen")
                    .join(RunGraph)
                    .limit(1)
                )
                if existing:
                    print(f"Sample kitchen already present: {existing.id}")
                    return
                actor, raw = await issue_api_key(db, settings, "M4 sample kitchen")
            twin_id = uuid5(actor.id, "m4-south-denver")
            if existing_run := await db.scalar(
                select(RunGraph.id).where(RunGraph.twin_id == twin_id).limit(1)
            ):
                print(f"Sample run: {existing_run}")
                return
            client = demo_registry()
            if not await recipes_present(db):
                await create_seed_recipes(db, client, actor.id)
            await seed_diets(db)
            twin = topology(client).record(actor.id, twin_id)
            db.add(twin)
            await db.flush()
            orders = await sample_orders(
                db,
                actor.id,
                secret.get_secret_value().encode(),
                datetime.now(UTC) + timedelta(days=1),
            )
            run = await compile_run(
                db, twin, orders, client, secret.get_secret_value().encode(), actor.id
            )
        print(f"Sample twin: {twin_id}\nSample run: {run.id}")
        if not os.getenv("LIBREKITCHEN_SEED_API_KEY"):
            print(f"Sample kitchen X-API-Key: {raw}")
    finally:
        await factory.kw["bind"].dispose()


if __name__ == "__main__":
    asyncio.run(seed_ops(Settings()))
