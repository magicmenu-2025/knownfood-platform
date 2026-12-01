from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from packages.core.enums import AllergenCode, AllergenState, LicenseTier, VerificationTier
from packages.core.models import (
    AllergenAssessment,
    EvidenceArtifact,
    OffProduct,
    ProductFormulation,
)


def evidence(tier=LicenseTier.PUBLIC_FACTUAL_CLEAN):
    return EvidenceArtifact(
        source_system="synthetic_label",
        source_url="https://example.org/label",
        s3_raw_key="fixtures/label",
        license_tier=tier,
        retrieved_at=datetime.now(UTC),
        raw_excerpt_jsonb={},
        checksum="synthetic-checksum",
    )


def test_license_firewall_both_directions(db, formulation):
    odbl = LicenseTier.ODBL_SHARE_ALIKE_ISOLATED
    with pytest.raises(IntegrityError, match="ck_evidence_clean_license"), db.begin_nested():
        db.add(evidence(odbl))
        db.flush()
    with pytest.raises(IntegrityError, match="ck_formulation_clean_license"), db.begin_nested():
        db.add(
            ProductFormulation(
                product_id=formulation.product_id,
                version_num=2,
                effective_to=formulation.effective_from,
                effective_from=formulation.effective_from,
                is_current=False,
                license_tier=odbl,
                content_hash="off",
                nutrition_jsonb=formulation.nutrition_jsonb,
                storage_profile_jsonb={},
                packaging_hierarchy_jsonb={},
            )
        )
        db.flush()
    for tier in (odbl, LicenseTier.PUBLIC_FACTUAL_CLEAN):
        obj = OffProduct(
            code="test",
            source_url="https://example.org/off",
            retrieved_at=datetime.now(UTC),
            license_tier=tier,
            payload={},
        )
        if tier == odbl:
            db.add(obj)
            db.flush()
        else:
            obj.code = "different"
            with pytest.raises(IntegrityError, match="ck_off_only"), db.begin_nested():
                db.add(obj)
                db.flush()


@pytest.mark.parametrize(
    "raw", ["C", "NII", " nk ", None, "", "\tNII\n", "Not Known", "Not Intentionally Included"]
)
def test_no_raw_claim_upgrades_to_free_from(db, formulation, raw):
    source = evidence()
    db.add(source)
    db.flush()
    with pytest.raises(IntegrityError, match="ck_allergen_source_mapping"), db.begin_nested():
        db.add(
            AllergenAssessment(
                formulation_id=formulation.id,
                allergen_code=AllergenCode.EGGS,
                state=AllergenState.VERIFIED_FREE_FROM,
                source_code_raw=raw,
                confidence_score=Decimal(1),
                verification_tier=VerificationTier.VERIFIED,
                evidence_id=source.id,
            )
        )
        db.flush()


def test_evidence_required_and_immutable(db, formulation):
    source = evidence()
    db.add(source)
    db.flush()
    for statement in [
        sa.update(EvidenceArtifact).values(source_system="changed"),
        sa.delete(EvidenceArtifact),
    ]:
        with pytest.raises(IntegrityError, match="append-only"), db.begin_nested():
            db.execute(statement)
    with pytest.raises(IntegrityError, match="foreign key"), db.begin_nested():
        db.add(
            AllergenAssessment(
                formulation_id=formulation.id,
                allergen_code=AllergenCode.MILK,
                state=AllergenState.UNKNOWN,
                source_code_raw=None,
                confidence_score=Decimal(0),
                verification_tier=VerificationTier.SOURCE_REPORTED,
                evidence_id=uuid4(),
            )
        )
        db.flush()


def test_formulation_versions_and_search(db, formulation):
    with pytest.raises(IntegrityError, match="new formulation version"), db.begin_nested():
        db.execute(
            sa.update(ProductFormulation)
            .where(ProductFormulation.id == formulation.id)
            .values(content_hash="overwrite")
        )
    with pytest.raises(IntegrityError, match="ux_current_formulation"), db.begin_nested():
        db.add(
            ProductFormulation(
                product_id=formulation.product_id,
                version_num=2,
                nutrition_jsonb=formulation.nutrition_jsonb,
                storage_profile_jsonb={},
                packaging_hierarchy_jsonb={},
                license_tier=formulation.license_tier,
                content_hash="second",
            )
        )
        db.flush()
    formulation.is_current = False
    formulation.effective_to = db.scalar(sa.select(sa.func.clock_timestamp()))
    db.flush()
    db.add(
        ProductFormulation(
            product_id=formulation.product_id,
            version_num=2,
            nutrition_jsonb=formulation.nutrition_jsonb,
            storage_profile_jsonb={},
            packaging_hierarchy_jsonb={},
            license_tier=formulation.license_tier,
            content_hash="second",
        )
    )
    db.flush()
    assert (
        db.scalar(
            sa.select(sa.func.count())
            .select_from(ProductFormulation)
            .where(ProductFormulation.product_id == formulation.product_id)
        )
        == 2
    )
    assert db.execute(
        sa.text("""SELECT search_tsv @@ plainto_tsquery('english', 'soup')
        FROM canonical_core.canonical_products WHERE id = :id"""),
        {"id": formulation.product_id},
    ).scalar_one()
