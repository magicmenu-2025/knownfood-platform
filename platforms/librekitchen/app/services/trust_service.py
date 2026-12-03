import base64
import binascii
import re
from typing import Literal, cast
from uuid import UUID

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ApiKey, DagRevision, Json, RecipeDag, TelemetryProof, TrustAttestation
from app.services.dag_models import (
    HASH_PATTERN,
    AttestationInput,
    Verification,
    canonical_json,
    revision_hash,
)
from app.services.dag_service import fail, get_dag, get_revision

TrustTier = Literal[0, 1, 2, 3]


def signature_payload(content_hash_sha256: str, scope_jsonb: Json) -> bytes:
    return f"{content_hash_sha256}:{canonical_json(scope_jsonb)}".encode()


def public_key(pem: str) -> Ed25519PublicKey:
    key = serialization.load_pem_public_key(pem.encode())
    if not isinstance(key, Ed25519PublicKey):
        raise ValueError("An Ed25519 public key is required")
    return key


def normalize_pem(pem: str) -> str:
    return (
        public_key(pem)
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )


def decode_signature(value: str) -> bytes:
    decoded = base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)
    if len(decoded) != 64:
        raise ValueError("An Ed25519 signature must be 64 bytes")
    return decoded


def signature_valid(pem: str, encoded: str, content_hash: str, scope: Json) -> bool:
    try:
        public_key(pem).verify(decode_signature(encoded), signature_payload(content_hash, scope))
    except (ValueError, binascii.Error, InvalidSignature, UnsupportedAlgorithm):
        return False
    return True


def lint_qualified(revision: DagRevision) -> bool:
    return (
        revision.lint_report_jsonb.get("errors") == []
        and revision.lint_report_jsonb.get("all_concepts_resolved") is True
    )


class TrustService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def promote_to_telemetry_proven(
        self, revision_id: UUID, run_graph_id: UUID, assertion_hash: str
    ) -> DagRevision:
        if re.fullmatch(HASH_PATTERN, assertion_hash) is None:
            raise fail(422, "INVALID_ASSERTION_HASH")
        revision = await get_revision(self.db, revision_id, lock=True)
        dag = await get_dag(self.db, revision.dag_id)
        if revision_hash(dag, revision) != revision.content_hash_sha256:
            raise fail(409, "REVISION_HASH_MISMATCH")
        if revision.trust_tier < 1 or not lint_qualified(revision):
            raise fail(409, "LINT_TIER_REQUIRED")
        proof = await self.db.get(TelemetryProof, revision.id)
        if proof is None:
            self.db.add(
                TelemetryProof(
                    revision_id=revision.id,
                    run_graph_id=run_graph_id,
                    assertion_hash=assertion_hash,
                )
            )
        elif (run_graph_id, assertion_hash) != (proof.run_graph_id, proof.assertion_hash):
            raise fail(409, "TELEMETRY_PROOF_ALREADY_RECORDED")
        revision.trust_tier = max(revision.trust_tier, 2)
        await self.db.flush()
        return revision

    async def attest(
        self, revision_id: UUID, signer_id: UUID, payload: AttestationInput
    ) -> tuple[DagRevision, TrustAttestation]:
        revision = await get_revision(self.db, revision_id, lock=True)
        dag = await get_dag(self.db, revision.dag_id)
        if revision_hash(dag, revision) != revision.content_hash_sha256:
            raise fail(409, "REVISION_HASH_MISMATCH")
        if revision.trust_tier < 1 or not lint_qualified(revision):
            raise fail(409, "LINT_TIER_REQUIRED")

        signer = await self.db.get(ApiKey, signer_id)
        if (
            signer is None
            or not signer.is_active
            or not signer.signer_role
            or not signer.public_key_pem
        ):
            raise fail(403, "REGISTERED_SIGNER_REQUIRED")
        if (payload.signer_id is not None and payload.signer_id != signer.id) or (
            payload.signer_role is not None and payload.signer_role != signer.signer_role
        ):
            raise fail(403, "SIGNER_IDENTITY_MISMATCH")
        if payload.public_key_pem is not None:
            try:
                match = normalize_pem(payload.public_key_pem) == signer.public_key_pem
            except (ValueError, UnsupportedAlgorithm):
                match = False
            if not match:
                raise fail(403, "SIGNER_KEY_MISMATCH")
        if not signature_valid(
            signer.public_key_pem,
            payload.signature_b64,
            revision.content_hash_sha256,
            payload.scope_jsonb,
        ):
            raise fail(422, "INVALID_ATTESTATION_SIGNATURE")

        signature = base64.b64encode(decode_signature(payload.signature_b64)).decode()
        attestation = await self.db.scalar(
            select(TrustAttestation).where(
                TrustAttestation.revision_id == revision.id,
                TrustAttestation.signer_id == signer.id,
                TrustAttestation.signature_b64 == signature,
            )
        )
        if attestation is not None:
            if attestation.revoked_at is not None:
                raise fail(409, "ATTESTATION_REVOKED")
            if (
                attestation.public_key_pem != signer.public_key_pem
                or attestation.signer_role != signer.signer_role
                or canonical_json(attestation.scope_jsonb) != canonical_json(payload.scope_jsonb)
            ):
                raise fail(409, "ATTESTATION_RECORD_MISMATCH")
        else:
            attestation = TrustAttestation(
                revision_id=revision.id,
                signer_id=signer.id,
                signer_role=signer.signer_role,
                public_key_pem=signer.public_key_pem,
                signature_b64=signature,
                scope_jsonb=payload.scope_jsonb,
            )
            self.db.add(attestation)
        revision.trust_tier = 3
        await self.db.flush()
        return revision, attestation

    async def verify(self, revision_id: UUID) -> Verification:
        rows = (
            await self.db.execute(
                select(DagRevision, RecipeDag, TelemetryProof, TrustAttestation, ApiKey)
                .join(RecipeDag, RecipeDag.id == DagRevision.dag_id)
                .outerjoin(TelemetryProof, TelemetryProof.revision_id == DagRevision.id)
                .outerjoin(
                    TrustAttestation,
                    and_(
                        TrustAttestation.revision_id == DagRevision.id,
                        TrustAttestation.revoked_at.is_(None),
                    ),
                )
                .outerjoin(ApiKey, ApiKey.id == TrustAttestation.signer_id)
                .where(DagRevision.id == revision_id)
            )
        ).all()
        if not rows:
            raise fail(404, "REVISION_NOT_FOUND")
        revision, dag, proof, _, _ = rows[0]
        hash_valid = revision.content_hash_sha256 == revision_hash(dag, revision)
        active = 0
        valid = 0
        for _, _, _, entry, signer in rows:
            if entry is None:
                continue
            active += 1
            if (
                hash_valid
                and signer is not None
                and signer.is_active
                and signer.signer_role == entry.signer_role
                and signer.public_key_pem == entry.public_key_pem
                and signature_valid(
                    entry.public_key_pem,
                    entry.signature_b64,
                    revision.content_hash_sha256,
                    entry.scope_jsonb,
                )
            ):
                valid += 1
        effective = 0
        if hash_valid and lint_qualified(revision):
            effective = 2 if proof and re.fullmatch(HASH_PATTERN, proof.assertion_hash) else 1
            if valid:
                effective = 3
        return Verification(
            revision_id=revision.id,
            valid=hash_valid and valid == active and revision.trust_tier == effective,
            content_hash_valid=hash_valid,
            trust_tier=cast(TrustTier, revision.trust_tier),
            effective_trust_tier=cast(TrustTier, effective),
            active_attestations=active,
            valid_attestations=valid,
        )
