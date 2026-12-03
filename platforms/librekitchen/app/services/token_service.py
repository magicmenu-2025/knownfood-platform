"""HMAC envelope with authenticated expiration and a unique, opaque snapshot identifier."""

import base64
import binascii
import hashlib
import hmac
import json
import re
import secrets
import time
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Json, ScopedToken
from app.services.constraint_merger import CompiledConstraintEnvelope
from app.services.dag_models import canonical_json
from app.services.dag_service import fail
from openfood_schemas.persona import Nutrient, PersonaV1

FORBIDDEN = {
    "patient",
    "patientname",
    "mrn",
    "dob",
    "email",
    "ownersubjectid",
    "fhirnutritionorderrefs",
    "birthdate",
    "dateofbirth",
    "diagnosis",
    "diagnoses",
    "patientid",
    "medicalrecordnumber",
}


class PrivacyLeakError(ValueError):
    pass


def audit_privacy(value: Any) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = re.sub(r"[^a-z0-9]", "", key.lower())
            if normalized in FORBIDDEN or any(
                part in normalized for part in ("icd10", "snomed", "diagnos")
            ):
                raise PrivacyLeakError("Forbidden key in scoped constraints")
            audit_privacy(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            audit_privacy(item)


def token_payload(envelope: CompiledConstraintEnvelope) -> Json:
    rules = envelope.model_dump(mode="json", exclude_none=True)
    payload = {
        "type": "SCOPED_CONSTRAINT_TOKEN",
        "allergen_exclusions": rules["allergies"],
        "additive_exclusions": [
            a for a in rules["banned_additives"] if a.startswith(("e", "ins-", "cas-"))
        ],
        "cultural_laws": rules["dietary_laws"],
        "reheat_capability": rules["reheat_equipment"],
        "conflicts": [],
    }
    for conflict in rules["conflicts"]:
        summary = {"dimension": "NUTRIENT", "resolution": "REVIEW_REQUIRED"}
        if conflict["nutrient"] in Nutrient._value2member_map_:
            summary["nutrient"] = conflict["nutrient"]
        if summary not in payload["conflicts"]:
            payload["conflicts"].append(summary)
    for name in ("daily_nutrient_envelope", "per_meal_nutrient_envelope"):
        limits = {k: v for k, v in rules[name].items() if k in Nutrient._value2member_map_}
        if limits:
            payload[name] = limits
    if rules.get("iddsi"):
        payload["iddsi"] = rules["iddsi"]
    return payload


def validate_token_payload(payload: Json) -> None:
    audit_privacy(payload)
    if payload.get("type") != "SCOPED_CONSTRAINT_TOKEN":
        raise ValueError("Invalid scoped token type")
    PersonaV1.model_validate(payload)


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def mint_token(payload: Json, secret: bytes, expires_at: int) -> str:
    validate_token_payload(payload)
    if len(secret) < 32 or expires_at <= time.time():
        raise ValueError("Invalid signing key or expiry")
    body = b64(canonical_json(payload).encode())
    signed = f"lk1.{expires_at}.{secrets.token_hex(16)}.{body}"
    return f"{signed}.{b64(hmac.digest(secret, signed.encode(), 'sha256'))}"


def verify_token(token: str, secret: bytes) -> Json:
    try:
        version, exp, nonce, body, signature = token.split(".")
        signed = token.rsplit(".", 1)[0]
        expected = b64(hmac.digest(secret, signed.encode(), "sha256"))
        if (
            len(secret) < 32
            or version != "lk1"
            or len(nonce) != 32
            or not hmac.compare_digest(expected, signature)
            or int(exp) <= time.time()
        ):
            raise ValueError
        payload: Json = json.loads(
            base64.b64decode(body + "=" * (-len(body) % 4), altchars=b"-_", validate=True)
        )
        validate_token_payload(payload)
        return payload
    except (ValueError, TypeError, AttributeError, binascii.Error) as error:
        raise ValueError("Invalid or expired scoped token") from error


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def scoped_snapshot(
    db: AsyncSession, token: str, signing_key: bytes, actor_id: UUID
) -> tuple[ScopedToken, CompiledConstraintEnvelope]:
    try:
        verify_token(token, signing_key)
    except ValueError as error:
        raise fail(401, "INVALID_SCOPED_TOKEN") from error
    row = await db.scalar(
        select(ScopedToken)
        .where(
            ScopedToken.token_hash == token_hash(token),
            ScopedToken.revoked_at.is_(None),
            ScopedToken.expires_at > datetime.now(UTC),
            ScopedToken.audience.in_(["recipe-compiler", str(actor_id)]),
        )
        .with_for_update(read=True)
    )
    if row is None:
        raise fail(401, "INVALID_SCOPED_TOKEN")
    return row, CompiledConstraintEnvelope.model_validate(row.compiled_constraints_jsonb)


def issue_scope(
    db: AsyncSession,
    persona_id: UUID,
    envelope: CompiledConstraintEnvelope,
    secret: bytes,
    ttl: int,
    audience: str,
) -> tuple[str, datetime]:
    expiry = int(datetime.now(UTC).timestamp()) + ttl
    token = mint_token(token_payload(envelope), secret, expiry)
    expires_at = datetime.fromtimestamp(expiry, UTC)
    db.add(
        ScopedToken(
            token_hash=token_hash(token),
            persona_id=persona_id,
            audience=audience,
            compiled_constraints_jsonb=envelope.model_dump(mode="json", exclude_none=True),
            expires_at=expires_at,
        )
    )
    return token, expires_at
