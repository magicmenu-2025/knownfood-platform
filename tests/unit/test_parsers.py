from datetime import date
from uuid import uuid4

import pytest

from packages.core.enums import AllergenCode, AllergenState, Channel
from packages.core.parsers.allergen_engine import assess_allergens
from packages.core.parsers.nutrition_validator import FAT_CALORIE_MISMATCH, validate_nutrition
from packages.core.parsers.pack_size import parse_pack_size
from packages.core.parsers.storage_classifier import classify_storage
from packages.core.pricing.estimator_v1 import PriceBaseline, estimate_price
from packages.core.schemas.profiles import Nutrients, Serving


@pytest.mark.parametrize(
    ("label", "count", "quantity", "unit"),
    [
        ("12/1 QT", 12, 1, "qt"),
        ("4/5 LB", 4, 5, "lb"),
        ("6/#10 CN", 6, 1, "ea"),
        ("36/1.55 OZ", 36, 1.55, "oz"),
        ("12/12 EA", 12, 12, "ea"),
        ("40 LB", 1, 40, "lb"),
        ("1/25 LB", 1, 25, "lb"),
        ("24/16.9 FL OZ", 24, 16.9 * 29.5735295625, "ml"),
        ("4/5 LB (CW)", 4, 5, "lb"),
        ("4/1 GAL", 4, 1, "ga"),
        ("40 LB AVG", 1, 40, "lb"),
    ],
)
def test_pack(label, count, quantity, unit):
    pack = parse_pack_size(label)
    assert (pack.case_count, pack.inner_unit_qty, pack.inner_unit_uom) == (count, quantity, unit)
    assert pack.hierarchy(servings_per_inner_unit=8).servings_per_case == 8 * count
    assert pack.is_catch_weight == ("CW" in label or "AVG" in label)
    if "#10" in label:
        assert pack.total_mass_g is None and pack.total_volume_ml is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("NII", "NOT_INTENTIONALLY_INCLUDED"),
        ("NK", "UNKNOWN"),
        (None, "UNKNOWN"),
        ("", "UNKNOWN"),
        ("C", "CONTAINS"),
        ("M", "MAY_CONTAIN_SHARED_EQUIPMENT"),
        ("MC", "MAY_CONTAIN_SHARED_EQUIPMENT"),
        ("SF", "MAY_CONTAIN_SHARED_FACILITY"),
        ("VERIFIED_FREE_FROM", "UNKNOWN"),
    ],
)
def test_codes(raw, expected):
    results = assess_allergens(uuid4(), codes={AllergenCode.MILK: raw})
    assert results[0].state == expected
    assert all(row.state != AllergenState.VERIFIED_FREE_FROM for row in results)


def test_text():
    results = {
        row.allergen_code: row.state
        for row in assess_allergens(
            uuid4(),
            "Whey, tofu. Contains: tahini. May contain eggs. Processed on shared equipment with peanuts. Manufactured in a facility with shrimp.",
        )
    }
    assert results["milk"] == results["soybeans"] == results["sesame"] == "CONTAINS"
    assert results["eggs"] == results["peanuts"] == "MAY_CONTAIN_SHARED_EQUIPMENT"
    assert results["crustacean_shellfish"] == "MAY_CONTAIN_SHARED_FACILITY"


def test_nutrition():
    nutrients = Nutrients(calories=40, fat_g=10.6, sodium_mg=0)
    profile = validate_nutrition(Serving.model_validate({"quantity": 25, "unit": "G"}), nutrients)
    assert profile.anomaly_flags == [FAT_CALORIE_MISMATCH]
    assert profile.per_100g.fat_g == pytest.approx(42.4)
    assert profile.per_serving.calories == 40
    assert profile.per_100g.sodium_mg == 0
    assert (
        validate_nutrition(
            Serving.model_validate({"quantity": 25, "unit": "ML"}), nutrients
        ).per_100g.fat_g
        is None
    )


@pytest.mark.parametrize(
    ("label", "zone", "minimum", "maximum", "flag", "domain"),
    [
        ("REF 33 - 40 DAIRY", "refrigerated", 33, 40, "dairy", "food"),
        ("REF 33 - 40 HI HUMIDITY", "refrigerated", 33, 40, "hi_humidity", "food"),
        ("REF 28 - 32 RAW", "refrigerated", 28, 32, "raw", "food"),
        ("FROZEN ICE CRM -10", "frozen", None, -10, "ice_cream", "food"),
        ("FROZEN 0", "frozen", None, 0, None, "food"),
        ("DRY FOOD", "ambient", None, None, None, "food"),
        ("DRY NONFOOD", "ambient", None, None, None, "non_food_disposable"),
        ("DRY AEROSOL", "ambient", None, None, None, "non_food_chemical"),
        ("DRY EQUIP / SUPPLIES", "ambient", None, None, None, "non_food_equipment"),
    ],
)
def test_storage(label, zone, minimum, maximum, flag, domain):
    profile, actual = classify_storage(label)
    assert (profile.zone, profile.temp_min_f, profile.temp_max_f, actual) == (
        zone,
        minimum,
        maximum,
        domain,
    )
    assert profile.handling_flags == ([flag] if flag else [])


def test_prices():
    day = date(2026, 1, 1)
    data = [
        PriceBaseline.model_validate(
            dict(
                category="protein",
                source="BLS",
                series="synthetic",
                source_url="https://www.bls.gov/",
                as_of_date=day,
                unit="lb",
                dollars_per_unit=3,
                synthetic=True,
            )
        )
    ]
    band = estimate_price(
        "protein", parse_pack_size("4/5 LB"), Channel.FOODSERVICE_BROADLINE, data, day
    )
    assert band and band.price_low < band.price_mid < band.price_high
    assert float(band.price_mid) == 55.50 and band.drivers_jsonb["synthetic"] is True
