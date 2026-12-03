import hashlib
from typing import Annotated, Self
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from pydantic import Field, model_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ApiKey, DietProtocol, Json
from app.services.constraint_merger import Rules
from app.services.dag_models import SLUG_PATTERN, InputModel, canonical_json, validate_semver
from app.services.dag_service import fail
from app.services.trust_service import decode_signature, public_key
from openfood_schemas.diet import (
    Attestation,
    Citation,
    DietProtocolV1,
    DietType,
    EvidenceGrade,
    FhirMappings,
)
from openfood_schemas.persona import Nutrient

SEED_SIGNER = "urn:librekitchen:seed-publisher"
SEED_PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEA/ME0eIUdNZwfKm2MBLY4Y0UA99/BxplLEtj2XZpTMks=
-----END PUBLIC KEY-----
"""
DIET_FIELDS = ("rules", "citations", "attestations", "fhir_mappings")


class DietInput(InputModel):
    slug: Annotated[str, Field(pattern=SLUG_PATTERN, max_length=120)]
    semver: Annotated[str, Field(max_length=100)] = "1.0.0"
    title: Annotated[str, Field(min_length=1, max_length=200)]
    track: DietType
    trust_tier: Annotated[int, Field(ge=0, le=3)]
    evidence_grade: EvidenceGrade
    issuing_body: Annotated[str, Field(min_length=1, max_length=200)]
    citations: list[Citation] = Field(default_factory=list)
    attestations: list[Attestation] = Field(default_factory=list)
    rules: Rules
    fhir_mappings: FhirMappings

    @property
    def canonical_uri(self) -> str:
        return f"lk:diet:{self.slug}@{self.semver}"

    @model_validator(mode="after")
    def validate_protocol(self) -> Self:
        validate_semver(self.semver)
        if self.track == "CLINICAL_REMEDIATION" and (
            self.trust_tier != 3 or not self.citations or not self.attestations
        ):
            raise ValueError("Clinical protocols require Tier 3, citations and attestations")
        return self

    def as_record(self) -> DietProtocol:
        data = self.model_dump(mode="json", exclude_none=True)
        for name in DIET_FIELDS:
            data[f"{name}_jsonb"] = data.pop(name)
        return DietProtocol(**data, canonical_uri=self.canonical_uri)

    @classmethod
    def from_record(cls, row: DietProtocol) -> Self:
        return cls.model_validate(
            {
                key: getattr(row, key + "_jsonb" if key in DIET_FIELDS else key)
                for key in cls.model_fields
            }
        )


def diet_wire(protocol: DietInput) -> Json:
    data = protocol.model_dump(mode="json", exclude_none=True)
    rules = data["rules"]
    wire: Json = {
        "diet_uri": "lk:diet:" + protocol.slug,
        "name": protocol.title,
        "type": protocol.track,
        **{
            k: data[k]
            for k in ("trust_tier", "evidence_grade", "citations", "attestations", "fhir_mappings")
        },
        "banned_additives": [
            code for code in rules["banned_additives"] if code.startswith(("e", "ins-", "cas-"))
        ],
    }
    for key in ("per_meal_nutrient_envelope", "daily_nutrient_envelope"):
        supported = {k: v for k, v in rules[key].items() if k in Nutrient._value2member_map_}
        # Both envelopes are required and nonempty in diet/v1. A zero calorie
        # floor expresses the domain's existing nonnegativity without inventing a target.
        wire[key] = supported or {"calories": {"minimum": 0}}
    for field, name, dimension in (
        ("max_upf_score", "upf_rule", "max_nova_group"),
        ("min_unique_plants_per_week", "plant_diversity_rule", "min_distinct_species_per_week"),
        ("max_glycemic_load_per_meal", "glycemic_load_rule", "max_per_meal"),
    ):
        if field in rules:
            wire[name] = {dimension: rules[field]}
    DietProtocolV1.model_validate(wire)
    return wire


def from_wire(protocol: DietProtocolV1) -> DietInput:
    data = protocol.model_dump(mode="json", exclude_none=True)
    rules = {
        name: data[name]
        for name in (
            "per_meal_nutrient_envelope",
            "daily_nutrient_envelope",
            "banned_additives",
        )
    }
    for field, mapping in (
        ("upf_rule", {"max_nova_group": "max_upf_score"}),
        ("plant_diversity_rule", {"min_distinct_species_per_week": "min_unique_plants_per_week"}),
        ("glycemic_load_rule", {"max_per_meal": "max_glycemic_load_per_meal"}),
    ):
        for key, value in data.get(field, {}).items():
            if key not in mapping:
                raise fail(422, "UNSUPPORTED_RULE", rule=key)
            rules[mapping[key]] = value
    return DietInput.model_validate(
        {
            "slug": data["diet_uri"].removeprefix("lk:diet:"),
            "title": data["name"],
            "track": data["type"],
            "issuing_body": "Open Food Commons",
            "rules": rules,
            **{
                k: data[k]
                for k in (
                    "trust_tier",
                    "evidence_grade",
                    "citations",
                    "attestations",
                    "fhir_mappings",
                )
            },
        }
    )


def diet_digest(data: Json) -> str:
    unsigned = {k: v for k, v in data.items() if k != "attestations"}
    return hashlib.sha256(canonical_json(unsigned).encode()).hexdigest()


def signing_bytes(digest: str, attestation: Json) -> bytes:
    metadata = {k: attestation[k] for k in ("algorithm", "signer_uri", "key_id", "signed_at")}
    return canonical_json({"payload_hash_sha256": digest, **metadata}).encode()


async def verify_governance(db: AsyncSession, protocol: DietInput) -> None:
    diet_wire(protocol)
    if protocol.track != "CLINICAL_REMEDIATION":
        return
    data = protocol.model_dump(mode="json", exclude_none=True)
    digest = diet_digest(data)
    for entry in data["attestations"]:
        if entry["algorithm"] != "Ed25519" or entry["payload_hash_sha256"] != digest:
            continue
        signer = entry["signer_uri"]
        if entry["key_id"] != signer + "#ed25519":
            continue
        if signer == SEED_SIGNER:
            pem = SEED_PUBLIC_KEY
        elif signer.startswith("urn:uuid:"):
            try:
                signer_id = UUID(signer.removeprefix("urn:uuid:"))
            except ValueError:
                continue
            registered = await db.get(ApiKey, signer_id)
            if not (
                registered
                and registered.is_active
                and registered.signer_role
                and registered.public_key_pem
            ):
                continue
            pem = registered.public_key_pem
        else:
            continue
        try:
            public_key(pem).verify(
                decode_signature(entry["signature_base64url"]), signing_bytes(digest, entry)
            )
            return
        except (ValueError, InvalidSignature):
            continue
    raise fail(422, "VERIFIED_CLINICAL_ATTESTATION_REQUIRED")


async def activated_diets(db: AsyncSession, uris: list[str]) -> list[DietProtocol]:
    result = []
    for uri in dict.fromkeys(uris):
        query = select(DietProtocol)
        if "@" in uri:
            query = query.where(DietProtocol.canonical_uri == uri)
        else:
            query = query.where(DietProtocol.slug == uri.removeprefix("lk:diet:"))
        record = await db.scalar(query)
        if record is None:
            raise fail(422, "UNKNOWN_DIET_PROTOCOL")
        await verify_governance(db, DietInput.from_record(record))
        result.append(record)
    return result
