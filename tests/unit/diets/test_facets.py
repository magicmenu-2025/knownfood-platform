import pytest

from packages.core.diets.additive_origin_classifier import classify_additives
from packages.core.diets.glp1_scorer import ScoreInput, score_glp1


def test_missing_statement_never_clears_any_flags():
    result = classify_additives(" ", ["whey"]).model_dump()
    assert all(v is None for k, v in result.items() if k.startswith("has_"))


def test_nested_ingredients_and_ambiguous_origin():
    result = classify_additives(
        "seasoning", ["potassium chloride", "disodium phosphate", "caseinate"]
    )
    assert result.has_kcl_salt_substitute and result.has_hidden_animal_derivative
    assert result.matched_phosphate_tokens == ["disodium phosphate"]
    assert (
        classify_additives("phospholipids, phosphatidylcholine").has_inorganic_phosphate_additive
        is False
    )
    assert classify_additives("mono- and diglycerides").has_hidden_animal_derivative is None
    assert classify_additives("champagne grapes").has_trace_ethanol_or_haram is False
    assert classify_additives("FD&C Red No. 40").has_artificial_dye


@pytest.mark.parametrize("fat,gi", [(0, 100), (10, 100), (15, 80), (16, 75), (31, 0)])
def test_fat_penalty(fat, gi):
    assert score_glp1(ScoreInput(fat_g=fat)).subscores["GI"] == gi


def test_scores_and_missing_measurements():
    yogurt = ScoreInput(
        kcal=100,
        protein_g=15,
        fat_g=2,
        energy_density_kcal_per_g=1,
        total_fiber_g=0,
        micronutrients={"vitamin_b12_ug": 0.6, "calcium_mg": 150},
        processing="MINIMALLY_PROCESSED",
        upf_marker_present=False,
    )
    assert score_glp1(yogurt).composite_score == 95
    fried = ScoreInput(
        kcal=400,
        protein_g=2,
        fat_g=32,
        moisture_pct=20,
        energy_density_kcal_per_g=4,
        total_fiber_g=0,
        micronutrients={"iron_mg": 0, "calcium_mg": 0},
        processing="ULTRA_PROCESSED",
        deep_fried=True,
    )
    assert score_glp1(fried).composite_score < 25
    assert score_glp1(ScoreInput()).composite_score is None
    assert score_glp1(yogurt.model_copy(update={"micronutrients": {}})).composite_score is None
    assert score_glp1(yogurt).meets_leucine_mps_threshold is None
