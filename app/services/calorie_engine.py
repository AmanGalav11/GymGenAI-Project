"""
Calorie Engine — Mifflin-St Jeor BMR, TDEE, macro targets.
"""
from dataclasses import dataclass
from datetime import date


ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "very_active": 1.725,
}

MACRO_SPLITS = {
    "loss":     {"protein": 0.40, "carbs": 0.30, "fats": 0.30},
    "gain":     {"protein": 0.30, "carbs": 0.45, "fats": 0.25},
    "maintain": {"protein": 0.30, "carbs": 0.40, "fats": 0.30},
}

GOAL_ADJUSTMENTS = {
    "loss":     -0.15,
    "gain":     +0.10,
    "maintain": 0.0,
}

KCAL_PER_G = {"protein": 4.0, "carbs": 4.0, "fats": 9.0}


@dataclass
class TargetResult:
    bmr: float
    tdee: float
    target_calories: float
    protein_g: float
    carbs_g: float
    fats_g: float
    macro_split: dict


def compute_bmr(weight_kg: float, height_cm: float, age_years: int, gender: str) -> float:
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age_years
    return round(base + 5 if gender.lower() == "male" else base - 161, 2)


def compute_tdee(bmr: float, activity_level: str) -> float:
    multiplier = ACTIVITY_MULTIPLIERS.get(activity_level.lower(), 1.2)
    return round(bmr * multiplier, 2)


def compute_targets(weight_kg: float, height_cm: float, dob: date, gender: str,
                    activity_level: str, goal: str) -> TargetResult:
    today = date.today()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    bmr = compute_bmr(weight_kg, height_cm, age, gender)
    tdee = compute_tdee(bmr, activity_level)
    adjustment = GOAL_ADJUSTMENTS.get(goal, 0.0)
    target_kcal = round(tdee * (1 + adjustment), 2)
    split = MACRO_SPLITS.get(goal, MACRO_SPLITS["maintain"])
    protein_g = round(target_kcal * split["protein"] / KCAL_PER_G["protein"], 1)
    carbs_g = round(target_kcal * split["carbs"] / KCAL_PER_G["carbs"], 1)
    fats_g = round(target_kcal * split["fats"] / KCAL_PER_G["fats"], 1)
    return TargetResult(
        bmr=bmr, tdee=tdee, target_calories=target_kcal,
        protein_g=protein_g, carbs_g=carbs_g, fats_g=fats_g,
        macro_split=split,
    )


def recompute_targets(user_profile: dict) -> dict:
    """Accepts a dict with keys matching Profile fields; returns serializable dict."""
    dob = user_profile.get("dob")
    if dob is None:
        from datetime import timedelta
        dob = date.today().replace(year=date.today().year - 25)  # default age 25
    elif not isinstance(dob, date):
        dob = date.fromisoformat(dob)
    result = compute_targets(
        weight_kg=user_profile["weight_kg"],
        height_cm=user_profile["height_cm"],
        dob=dob,
        gender=user_profile["gender"],
        activity_level=user_profile["activity_level"],
        goal=user_profile["goal"],
    )
    return {
        "tdee": result.tdee,
        "target_calories": result.target_calories,
        "protein_g": result.protein_g,
        "carbs_g": result.carbs_g,
        "fats_g": result.fats_g,
        "macro_split": result.macro_split,
    }
