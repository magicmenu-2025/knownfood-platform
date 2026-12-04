from packages.core.parsers.fdc_nutrition import source_nutrients
from services.pipelines.connectors.usda_fdc import gtin_identifiers


def test_branded_mass_basis_and_exact_source_locators():
    row = {
        "dataType": "Branded",
        "servingSizeUnit": "GRM",
        "labelNutrients": {"sodium": {"value": 94.9}, "potassium": {"value": 0}},
        "foodNutrients": [
            {
                "nutrient": {"id": 1093, "unitName": "mg"},
                "amount": 339,
                "foodNutrientDerivation": {
                    "description": "Calculated from value per serving size measure"
                },
            }
        ],
    }
    result = list(source_nutrients(row))
    assert result == [
        ("per_serving", "sodium_mg", 94.9, "labelNutrients.sodium.value", None),
        ("per_serving", "potassium_mg", 0, "labelNutrients.potassium.value", None),
        (
            "per_100g",
            "sodium_mg",
            339,
            "foodNutrients[0].amount",
            "Calculated from value per serving size measure",
        ),
    ]
    assert list(source_nutrients({**row, "servingSizeUnit": "MLT"})) == result[:2]


def test_fdc_intake_checks_gtin_without_changing_legacy_lookup():
    assert (
        gtin_identifiers("711535506324", check_digit=True)[0].identifier_value == "00711535506324"
    )
    assert gtin_identifiers("711535506325", check_digit=True) == []
    assert gtin_identifiers("000000000000", check_digit=True) == []
    assert gtin_identifiers("000000000000")
