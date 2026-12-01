from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from packages.core.enums import (
    AllergenCode,
    AllergenState,
    LicenseTier,
    VerificationTier,
    state_from_source,
)
from packages.core.schemas import (
    AllergenAssessmentDTO,
    BatchResolveRequest,
    FormulationSchema,
    NutritionProfile,
    PackagingHierarchy,
    PriceEstimateDTO,
    ProductDataSheet,
    StorageProfile,
)


def assessment(**changes):
    return {
        "allergen_code": "milk",
        "state": "UNKNOWN",
        "source_code_raw": None,
        "confidence_score": 0,
        "verification_tier": "source_reported",
        "evidence_id": str(uuid4()),
        **changes,
    }


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" C ", "CONTAINS"),
        ("nii", "NOT_INTENTIONALLY_INCLUDED"),
        ("NK", "UNKNOWN"),
        (None, "UNKNOWN"),
        ("", "UNKNOWN"),
        ("unrecognized", "UNKNOWN"),
    ],
)
def test_source_codes(raw, expected):
    assert state_from_source(raw).value == expected
    assert (
        AllergenAssessmentDTO.model_validate(
            assessment(source_code_raw=raw, state=expected)
        ).state.value
        == expected
    )


@pytest.mark.parametrize("state", ["verified_free_from", "FREE", "NII", "SAFE", "", None])
def test_invalid_allergen_states(state):
    with pytest.raises(ValidationError):
        AllergenAssessmentDTO.model_validate(assessment(state=state))


@pytest.mark.parametrize("raw", [None, " ", "C", "NII", "nk"])
def test_cannot_promote_unverified_code(raw):
    with pytest.raises(ValidationError):
        AllergenAssessmentDTO.model_validate(
            assessment(
                state="VERIFIED_FREE_FROM", source_code_raw=raw, verification_tier="verified"
            )
        )


def test_evidence_and_verification_required():
    with pytest.raises(ValidationError):
        AllergenAssessmentDTO.model_validate(assessment(evidence_id=None))
    with pytest.raises(ValidationError):
        AllergenAssessmentDTO.model_validate(
            assessment(state="VERIFIED_FREE_FROM", source_code_raw="certified")
        )
    for state, source in zip(
        AllergenState,
        ["C", "shared equipment", "shared facility", "NII", "certified", "NK"],
        strict=True,
    ):
        dto = AllergenAssessmentDTO.model_validate(
            assessment(
                state=state, source_code_raw=source, verification_tier=VerificationTier.VERIFIED
            )
        )
        assert dto.state == state
    assert len(AllergenCode) == 15


@pytest.mark.parametrize("raw_pack", ["12/1 QT", "4/5 LB", "6/#10 CN", "36/1.55 OZ", "40 LB"])
def test_pack_and_serving_units(raw_pack):
    packed = PackagingHierarchy.model_validate(
        {
            "case": {"inner_pack": {"consumer_unit": {"serving": {"quantity": 30, "unit": " G "}}}},
            "pack_string_raw": raw_pack,
            "pricing_uom": "CS",
        }
    )
    assert packed.model_dump()["case"]["inner_pack"]["consumer_unit"]["serving"] == {
        "quantity": 30,
        "unit": "g",
    }
    assert packed.pack_string_raw == raw_pack


def test_storage_and_unknown_nutrients():
    profile = NutritionProfile.model_validate(
        {"per_serving": {"sodium_mg": 0}, "per_100g": {"protein_g": 5, "phosphorus_mg": 82}}
    )
    assert profile.per_serving.protein_g is None
    assert profile.per_serving.sodium_mg == 0
    assert profile.per_100g.phosphorus_mg == 82
    with pytest.raises(ValidationError):
        StorageProfile.model_validate({"zone": "frozen", "temp_min_f": 25, "temp_max_f": 15})


def test_composition_references_match_workflow_contains_and_nutrition_units():
    root, salt, broth = uuid4(), uuid4(), uuid4()
    product = uuid4()
    data = {
        "id": uuid4(),
        "product_id": product,
        "version_num": 1,
        "effective_from": datetime.now(UTC),
        "is_current": True,
        "nutrition_jsonb": {"per_serving": {"calories": 45, "sodium_mg": 120}},
        "storage_profile_jsonb": {},
        "packaging_hierarchy_jsonb": {},
        "content_hash": "synthetic",
        "license_tier": "PUBLIC_FACTUAL_CLEAN",
        "ingredient_nodes": [
            {"id": root, "name": "Soup"},
            {"id": salt, "name": "Salt"},
            {"id": broth, "name": "Broth"},
        ],
        "ingredient_edges": [
            {
                "parent_node_id": root,
                "child_node_id": salt,
                "order_index": 1,
                "depth": 1,
                "is_sub_ingredient": True,
            },
            {
                "parent_node_id": None,
                "child_node_id": root,
                "order_index": 0,
                "depth": 0,
                "is_sub_ingredient": False,
            },
            {
                "parent_node_id": root,
                "child_node_id": broth,
                "order_index": 0,
                "depth": 1,
                "is_sub_ingredient": True,
            },
        ],
        "allergen_assessments": [assessment()],
    }
    form = FormulationSchema.model_validate(data)
    assert form.ingredient_ids() == [str(root)]
    assert form.ingredient_ids(root) == [str(broth), str(salt)]
    assert form.nutrition_jsonb.per_serving.model_dump(exclude_none=True) == {
        "calories": 45,
        "sodium_mg": 120,
    }
    pds = {
        "id": product,
        "slug": "soup",
        "canonical_name": "Soup",
        "item_domain": "food",
        "is_retail": False,
        "is_foodservice": True,
        "status": "active",
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
        "formulation": data,
    }
    with pytest.raises(ValidationError, match="missing evidence"):
        ProductDataSheet.model_validate(pds)
    pds["evidence"] = [
        {
            "id": form.allergen_assessments[0].evidence_id,
            "source_system": "brand",
            "source_url": "https://example.org/soup",
            "license_tier": "PUBLIC_FACTUAL_CLEAN",
            "retrieved_at": datetime.now(UTC),
            "checksum": "synthetic",
        }
    ]
    sheet = ProductDataSheet.model_validate(pds)
    assert sheet == ProductDataSheet.model_validate_json(sheet.model_dump_json())
    with pytest.raises(ValidationError):
        FormulationSchema.model_validate(
            {**data, "license_tier": LicenseTier.ODBL_SHARE_ALIKE_ISOLATED}
        )


def test_batch_lookup_preserves_gtin_leading_zero():
    raw = {"identifier_type": "GTIN_14", "identifier_value": "00123456789012", "namespace": "GS1"}
    req = BatchResolveRequest.model_validate({"identifiers": [raw]})
    assert req.identifiers[0].identifier_value == raw["identifier_value"]
    with pytest.raises(ValidationError):
        BatchResolveRequest.model_validate(
            {"identifiers": [{**raw, "identifier_value": 123456789012}]}
        )


def test_price_estimate_rejects_inverted_range_and_private_fields():
    sample = {
        "channel": "foodservice_broadline",
        "pricing_uom": "CS",
        "region_code": "US",
        "price_low": 20,
        "price_mid": 22,
        "price_high": 25,
        "normalized_unit_price_mid": "1.50",
        "normalized_uom": "LB",
        "confidence_score": 0.5,
        "methodology_version": "test",
        "as_of_date": "2026-01-01",
        "drivers_jsonb": {},
    }
    PriceEstimateDTO.model_validate(sample)
    for changes in ({"price_high": 21}, {"customer_invoice_price": 13}):
        with pytest.raises(ValidationError):
            PriceEstimateDTO.model_validate({**sample, **changes})
