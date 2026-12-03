"""Install immutable LibreKitchen editions of the five M3 protocols."""

import asyncio

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db.models import DietProtocol, Json
from app.db.session import make_session_factory
from app.services.diet_service import DietInput, verify_governance

FIMC = {
    "title": "Food is Medicine Coalition Medically Tailored Meal Nutrition Standards",
    "uri": "https://fimcoalition.org/wp-content/uploads/2025/09/"
    "Food-is-Medicine-Coalition-Medically-Tailored-Meal-Nutrition-Standards.pdf",
}
MTG = {
    "title": "Feeding America and Academy of Nutrition and Dietetics MTG standards",
    "uri": "https://www.feedingamerica.org/about-us/press-room/"
    "feeding-america-academy-nutrition-dietetics-release-MTGs",
}
GUT = {
    "title": "American Gut: an Open Platform for Citizen Science Microbiome Research",
    "uri": "https://doi.org/10.1128/mSystems.00031-18",
}
OMEGA = {
    "title": "Effect of Marine-Derived n-3 Polyunsaturated Fatty Acids on CRP, IL-6 and TNF",
    "uri": "https://doi.org/10.1371/journal.pone.0088103",
}

# Detached publisher attestations cover the normalized protocol and signer metadata.
ATTESTATIONS: dict[str, Json] = {
    "fimc-diabetic-friendly": {
        "algorithm": "Ed25519",
        "key_id": "urn:librekitchen:seed-publisher#ed25519",
        "payload_hash_sha256": "d9d503792dd17a389682ec46fa8785e8d8ff6f32e20dfde2ff040fd5fcab7116",
        "signature_base64url": (
            "EC65u_w5hSvZa6CBPDPQ0RvteB_zIZJWXN4dHaV-XnBIBFwoWfCHyUxWBwVuWThnU1gyL5G31amYR7rffWWABw"
        ),
        "signed_at": "2026-12-02T03:47:22Z",
        "signer_uri": "urn:librekitchen:seed-publisher",
    },
    "fimc-heart-healthy": {
        "algorithm": "Ed25519",
        "key_id": "urn:librekitchen:seed-publisher#ed25519",
        "payload_hash_sha256": "481688f21d41ad6f052fc7e618d61f2c80b26c6cfa70e9fa9abc3b77c848a129",
        "signature_base64url": (
            "e8gdkac_sFb5UXKBxCOxMx1iu5oSbjjq3PlA51vOAWXcNE4Pt69eUIiWfDFGfSa8w7_oizNDUbA1qRUowVuvDw"
        ),
        "signed_at": "2026-12-02T03:47:22Z",
        "signer_uri": "urn:librekitchen:seed-publisher",
    },
    "fimc-renal-eskd": {
        "algorithm": "Ed25519",
        "key_id": "urn:librekitchen:seed-publisher#ed25519",
        "payload_hash_sha256": "f1a6a264864a0e6e273897231c12fb9d8d0cc944b7c1f5fd2ef1f882dd381ffa",
        "signature_base64url": (
            "G4uOpPz6n14hpj22u8LGg6H9tANeXaBIAO6uNJYmIJL3q0NQ7Xe879GS3MX-2XYpthWLA82r9s5bJRvH342wAQ"
        ),
        "signed_at": "2026-12-02T03:47:22Z",
        "signer_uri": "urn:librekitchen:seed-publisher",
    },
}


def definitions() -> list[Json]:
    ban = ["trans_fat", "hfcs", "artificial_sweeteners"]
    meals: list[tuple[str, str, Json, Json, list[str], str | None]] = [
        (
            "fimc-heart-healthy",
            "Heart healthy",
            {"protein_g": 25, "fiber_g": 8},
            {"sodium_mg": 800, "saturated_fat_g": 7},
            ban,
            None,
        ),
        (
            "fimc-diabetic-friendly",
            "Diabetic friendly",
            {"carbs_g": 45, "fiber_g": 8},
            {"carbs_g": 60, "added_sugars_g": 6, "sodium_mg": 800},
            ban,
            "160670007",
        ),
        (
            "fimc-renal-eskd",
            "Renal ESKD",
            {"protein_g": 35},
            {"sodium_mg": 700, "potassium_mg": 900, "phosphorus_mg": 350},
            ["phosphate_additives", "potassium_chloride"],
            "33489005",
        ),
        (
            "flourishing-gut-diversity",
            "Gut diversity",
            {"fiber_g": 12},
            {},
            ["synthetic_emulsifiers", "artificial_sweeteners"],
            None,
        ),
        (
            "flourishing-anti-inflammatory",
            "Anti-inflammatory",
            {"omega3_mg": 500},
            {"added_sugars_g": 5},
            [],
            None,
        ),
    ]
    rows = []
    for slug, title, minima, maxima, additives, snomed in meals:
        clinical = slug.startswith("fimc-")
        limits: Json = {}
        for label, values in (("minimum", minima), ("maximum", maxima)):
            for nutrient, value in values.items():
                limits.setdefault(nutrient, {})[label] = value
        rules: Json = {"per_meal_nutrient_envelope": limits, "banned_additives": additives}
        if slug != "fimc-renal-eskd":
            rules["max_upf_score"] = 2 if clinical else 1
        if slug.endswith("gut-diversity"):
            rules.update(
                min_unique_plants_per_meal=5,
                min_unique_plants_per_week=30,
                max_glycemic_load_per_meal=15,
            )
        mapping = {
            "resource_type": "NutritionOrder",
            "fhir_path": "NutritionOrder.oralDiet.type",
            "protocol_path": "/diet_uri",
            "code_system_uri": "http://snomed.info/sct" if snomed else "urn:librekitchen:diet",
            "code": snomed or slug,
        }
        mappings = [mapping]
        if slug == "fimc-diabetic-friendly":
            # S5170 identifies the meal delivery service, not a diet type.
            mappings.append(
                {
                    **mapping,
                    "fhir_path": "NutritionOrder.extension",
                    "code_system_uri": "https://www.cms.gov/Medicare/Coding/HCPCSReleaseCodeSets",
                    "code": "S5170",
                }
            )
        rows.append(
            {
                "slug": slug,
                "title": title,
                "issuing_body": "LibreKitchen seed publisher",
                "track": "CLINICAL_REMEDIATION" if clinical else "PROACTIVE_FLOURISHING",
                "trust_tier": 3 if clinical else 2,
                "evidence_grade": "CLINICAL_GUIDELINE"
                if clinical
                else ("OBSERVATIONAL" if slug.endswith("gut-diversity") else "RCT_META"),
                "rules": rules,
                "citations": [FIMC, MTG]
                if clinical
                else [GUT if slug.endswith("gut-diversity") else OMEGA],
                "attestations": [ATTESTATIONS[slug]] if slug in ATTESTATIONS else [],
                "fhir_mappings": {
                    "fhir_version": "4.0.1",
                    "to_fhir_r4": mappings,
                    "from_fhir_r4": [mapping],
                },
            }
        )
    return rows


async def seed_diets(db: AsyncSession) -> None:
    for definition in definitions():
        protocol = DietInput.model_validate(definition)
        await verify_governance(db, protocol)
        row = protocol.as_record()
        values = {
            c.name: getattr(row, c.name)
            for c in DietProtocol.__table__.columns
            if c.name not in {"created_at", "id"}
        }
        await db.execute(
            insert(DietProtocol).values(**values).on_conflict_do_nothing(index_elements=["slug"])
        )

        stored = await db.scalars(select(DietProtocol).where(DietProtocol.slug == protocol.slug))
        if DietInput.from_record(stored.one()) != protocol:
            raise ValueError(f"Seed slug already contains a different protocol: {protocol.slug}")


async def main() -> None:
    sessions = make_session_factory(Settings())
    try:
        async with sessions.begin() as db:
            await seed_diets(db)
    finally:
        await sessions.kw["bind"].dispose()


if __name__ == "__main__":
    asyncio.run(main())
