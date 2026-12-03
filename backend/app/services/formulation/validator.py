"""Independent post-solve validation.

Recomputes every nutrient from the final rounded grams (not from solver output) and re-checks every
hard rule, including allergens and diet a second time. A formulation is only returned to a user if
`passed` is True.
"""
from typing import Any, Dict, Iterable, List

from app.services.formulation.candidates import DIET_ALLOWED, normalize_allergens
from app.services.formulation.optimizer import NUTRIENT_KEYS, nutrient

TOLERANCE = 0.02  # 2% for rounding


def compute_totals(ingredients: List[Dict[str, Any]]) -> Dict[str, float]:
    totals = {k: 0.0 for k in NUTRIENT_KEYS}
    for ing in ingredients:
        g = float(ing.get("grams_per_serving", 0.0))
        for k in NUTRIENT_KEYS:
            totals[k] += nutrient(ing, k) * g / 100.0
    return {k: round(v, 3) for k, v in totals.items()}


def ingredient_cost(ingredients: List[Dict[str, Any]]) -> float:
    return sum(float(i.get("grams_per_serving", 0.0)) * float(i.get("cost_per_kg_inr", 0.0)) / 1000.0 for i in ingredients)


def validate(
    ingredients: List[Dict[str, Any]],
    targets: Dict[str, Any],
    serving_g: float,
    budget_inr: float,
    processing_cost_inr: float,
    user_allergens: Iterable[str],
    diet_type: str,
) -> Dict[str, Any]:
    totals = compute_totals(ingredients)
    cost = ingredient_cost(ingredients) + processing_cost_inr
    checks: List[Dict[str, Any]] = []

    def check(code: str, ok: bool, observed: Any, limit: Any, hard: bool = True) -> None:
        checks.append({"code": code, "passed": bool(ok), "observed": observed, "limit": limit, "hard": hard})

    total_g = sum(float(i.get("grams_per_serving", 0.0)) for i in ingredients)
    check("SERVING_SIZE", abs(total_g - serving_g) <= 0.2, round(total_g, 1), serving_g)

    lo, hi = float(targets.get("iron_min_mg", 0)), float(targets.get("iron_max_mg", 999))
    check("IRON_RANGE", lo * (1 - TOLERANCE) <= totals["iron"] <= hi * (1 + TOLERANCE), round(totals["iron"], 2), [lo, hi])
    check("VIT_C_MIN", totals["vit_c"] >= float(targets.get("vit_c_min_mg", 0)) * (1 - TOLERANCE),
          round(totals["vit_c"], 1), targets.get("vit_c_min_mg"))
    check("ADDED_SUGAR_CAP", totals["added_sugar"] <= float(targets.get("added_sugar_max_g", 6)) * (1 + TOLERANCE),
          round(totals["added_sugar"], 2), targets.get("added_sugar_max_g"))
    check("SAT_FAT_CAP", totals["sat_fat"] <= float(targets.get("saturated_fat_max_g", 3)) * (1 + TOLERANCE),
          round(totals["sat_fat"], 2), targets.get("saturated_fat_max_g"))
    check("SODIUM_CAP", totals["sodium"] <= float(targets.get("sodium_max_mg", 150)) * (1 + TOLERANCE),
          round(totals["sodium"], 1), targets.get("sodium_max_mg"))
    if targets.get("energy_max_kcal"):
        check("ENERGY_MAX", totals["energy"] <= float(targets["energy_max_kcal"]) * (1 + TOLERANCE),
              round(totals["energy"], 0), targets["energy_max_kcal"])
    check("BUDGET", cost <= budget_inr * (1 + TOLERANCE), round(cost, 2), budget_inr)

    allergens = set(normalize_allergens(user_allergens))
    leaked = sorted({a for i in ingredients for a in normalize_allergens(i.get("allergens", [])) if a in allergens})
    check("ALLERGEN_FREE", not leaked, leaked, sorted(allergens))
    allowed = DIET_ALLOWED.get((diet_type or "vegetarian").lower(), DIET_ALLOWED["vegetarian"])
    bad_diet = sorted({i["name"] for i in ingredients if str(i.get("diet_class", "vegan")).lower() not in allowed})
    check("DIET_COMPLIANT", not bad_diet, bad_diet, diet_type)

    # Soft goals: reported, not blocking
    for code, key, tkey in (
        ("FOLATE_GOAL", "folate", "folate_min_ug"),
        ("B12_GOAL", "b12", "b12_min_ug"),
        ("CALCIUM_GOAL", "calcium", "calcium_min_mg"),
        ("PROTEIN_GOAL", "protein", "protein_min_g"),
        ("ENERGY_MIN_GOAL", "energy", "energy_min_kcal"),
    ):
        if targets.get(tkey):
            check(code, totals[key] >= float(targets[tkey]) * (1 - TOLERANCE), round(totals[key], 2), targets[tkey], hard=False)

    passed = all(c["passed"] for c in checks if c["hard"])
    return {"passed": passed, "checks": checks, "totals": totals, "cost_per_serving_inr": round(cost, 2)}
