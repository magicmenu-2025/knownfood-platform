from packages.core.schemas.profiles import Nutrients, NutritionProfile, Serving

FAT_CALORIE_MISMATCH = "SOURCE_FAT_CALORIE_MISMATCH_REVIEW_RECOMMENDED"


def validate_nutrition(
    serving: Serving | None,
    per_serving: Nutrients,
    per_100g: Nutrients | None = None,
    *,
    serving_mass_g: float | None = None,
) -> NutritionProfile:
    mass = (
        serving_mass_g
        if serving_mass_g is not None
        else (serving.quantity if serving and serving.unit == "g" else None)
    )
    supplied = (per_100g or Nutrients()).model_dump(exclude_none=True)
    if mass and mass > 0:
        for key, value in per_serving.model_dump(exclude_none=True).items():
            supplied.setdefault(key, value * 100 / mass)
    profile = NutritionProfile(per_serving=per_serving, per_100g=Nutrients.model_validate(supplied))
    if any(_mismatch(basis) for basis in (profile.per_serving, profile.per_100g)):
        profile.anomaly_flags.append(FAT_CALORIE_MISMATCH)
    return profile


def _mismatch(values: Nutrients) -> bool:
    calories, protein, carbs, fat = values.calories, values.protein_g, values.carbs_g, values.fat_g
    if calories is None:
        return False
    if fat is not None and 9 * fat - calories > 0.2 * calories:
        return True
    if protein is None or carbs is None or fat is None:
        return False
    estimate = 4 * protein + 4 * carbs + 9 * fat - 2 * min(carbs, values.fiber_g or 0)
    return abs(estimate - calories) > 0.2 * calories
