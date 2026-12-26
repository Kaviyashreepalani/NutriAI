"""Vitamin D food designer.

The food base is chosen by a mixed-integer optimiser over IFCT 2017 nutrient data; the vitamin D dose
comes only from a measured fortificant premix. No plant ingredient is credited towards the dose:
IFCT 2017 does report ergocalciferol (D2) in foods such as ragi and sesame, but plant D2 varies widely
with sun exposure, so it is reported separately and counted only in the worst-case safety total.
"""
from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from app.services.vitamin_d.safety import NASEM_OVER_70_IU
from app.services.assessment import reference as ref
from app.services.formulation.candidates import filter_candidate_ingredients, normalize_allergens
from app.services.formulation.optimizer import nutrient

NUTRIENTS = ("energy", "protein", "fat", "sat_fat", "fibre", "added_sugar", "calcium", "magnesium", "iron", "zinc", "vit_c",
             "folate", "sodium", "vit_d2", "vit_d3")
UNITS = {"energy": "kcal", "protein": "g", "fat": "g", "sat_fat": "g", "fibre": "g", "added_sugar": "g", "calcium": "mg",
         "magnesium": "mg", "iron": "mg", "zinc": "mg", "vit_c": "mg", "folate": "µg", "sodium": "mg"}
MAX_INGREDIENTS = 9
MIN_GRAMS = 0.3
# The dose, its overage and any natural D2 together may use at most half the ICMR-NIN upper limit,
# leaving the other half for sunlight-independent sources such as milk, oil and supplements.
# (ICMR-NIN's TUL covers intake from all sources.)
MAX_SHARE_OF_TUL = 0.5
DEFAULT_OVERAGE_PCT = 20.0
DEFAULT_POTENCY = 100_000  # IU per gram of premix
PROCESSING_COST_INR = 3.0
PREMIX_COST_INR = 0.5
EXCLUDED = ("Ginger", "Moringa", "Amaranth", "Horse Gram", "Garden Cress")  # strong taste: poor fit for these products

SWEET = ("Dates", "Raisins", "Jaggery")
Rule = Tuple[str, float, float]  # selector, min %, max %
FORMATS: Dict[str, Dict[str, Any]] = {
    "milkshake": {
        "serving": 25.0, "child_serving": 15.0, "min_age": 1, "liquid_ml": 200, "child_liquid_ml": 120, "fat_min_pct": 8.0,
        "rules": [("milk_or_soy", 35, 60), ("cereal_millet", 12, 35), ("oilseed_nut", 6, 20), ("fruit", 6, 25),
                  ("sweet", 0, 12), ("flavour", 1, 5), ("fat", 0, 0), ("pulse", 0, 20)],
    },
    "laddoo": {
        "serving": 30.0, "child_serving": 20.0, "min_age": 4, "liquid_ml": 0, "child_liquid_ml": 0, "fat_min_pct": 10.0,
        "rules": [("cereal_millet", 20, 45), ("oilseed_nut", 10, 30), ("sweet", 20, 32), ("fat", 4, 10),
                  ("milk_or_soy", 0, 20), ("fruit", 0, 10), ("flavour", 0.5, 4), ("pulse", 0, 25)],
    },
    "juice": {
        "serving": 15.0, "child_serving": 12.0, "min_age": 1, "liquid_ml": 200, "child_liquid_ml": 150, "fat_min_pct": 0.0,
        "rules": [("fruit", 80, 100), ("sweet", 0, 18), ("cereal_millet", 0, 0), ("oilseed_nut", 0, 0),
                  ("milk_or_soy", 0, 0), ("fat", 0, 0), ("flavour", 0, 2), ("pulse", 0, 0)],
    },
}
# A shake without any dairy is built sattu-style: roasted gram / sprouted moong and soy carry the protein.
DAIRY_FREE_SHAKE: List[Rule] = [("milk_or_soy", 0, 30), ("cereal_millet", 15, 40), ("oilseed_nut", 8, 25), ("fruit", 8, 28),
                                ("sweet", 0, 15), ("flavour", 1, 5), ("fat", 0, 0), ("pulse", 10, 45)]
# Per-ingredient caps (% of mix) that keep a product palatable.
TASTE_CAPS = {"Cocoa Powder (Unsweetened)": 5.0, "Cardamom Powder (Elaichi)": 1.5, "Cinnamon Powder (Dalchini)": 1.5,
              "Indian Gooseberry Powder (Amla)": 8.0, "Flaxseeds (Alsi)": 8.0, "Soybean Flour (Defatted)": 30.0}
JUICE_CAPS = {"Banana Powder": 25.0, "Mango Powder (Ripe)": 50.0, "Orange Fruit Powder": 50.0, "Guava Fruit Powder": 40.0,
              "Indian Gooseberry Powder (Amla)": 10.0}
MUSHROOM = "Oyster Mushroom Powder"

STRATEGIES = {
    "balanced": {"protein": 1.0, "calcium": 1.0, "magnesium": 0.4, "fibre": 0.3, "cost": 0.8},
    "budget": {"protein": 0.25, "calcium": 0.25, "magnesium": 0.1, "fibre": 0.1, "cost": 3.0},
    "bone": {"protein": 0.5, "calcium": 3.0, "magnesium": 0.8, "fibre": 0.0, "cost": 0.2},
}


def _selector(ing: Dict[str, Any]) -> str:
    name, cat = ing["name"], ing["category"]
    if cat == "dairy" or name.startswith("Soybean"):
        return "milk_or_soy"
    if any(k in name for k in SWEET):
        return "sweet"
    return {"cereal_millet": "cereal_millet", "oilseed_nut": "oilseed_nut", "fruit_veggie": "fruit", "sweetener_spice": "flavour",
            "fat": "fat", "pulse_legume": "pulse", "fungi": "fungi"}.get(cat, "other")


def premix(dose_iu: float, potency_iu_per_g: float, overage_pct: float, servings: int) -> Dict[str, Any]:
    """Fortificant weights. 1 ug vitamin D = 40 IU."""
    added_iu = dose_iu * (1 + overage_pct / 100.0)
    mg_per_serving = added_iu / potency_iu_per_g * 1000.0
    return {
        "label_iu": round(dose_iu), "label_ug": round(dose_iu / ref.IU_PER_UG_VIT_D, 2),
        "overage_pct": overage_pct, "added_iu": round(added_iu, 1), "added_ug": round(added_iu / ref.IU_PER_UG_VIT_D, 2),
        "potency_iu_per_g": potency_iu_per_g, "mg_per_serving": round(mg_per_serving, 3),
        "g_per_batch": round(mg_per_serving * servings / 1000.0, 4), "batch_servings": servings,
    }


def _limits(group: str) -> Dict[str, float]:
    rda = ref.RDA[group]
    # WHO suggests free sugars below 5 % of energy; one serving may use at most a third of that.
    sugar = min(6.0, rda["energy"] * 0.05 / 4.0 / 3.0)
    return {"energy_max": rda["energy"] * 0.12, "added_sugar_max": round(sugar, 1), "sat_fat_max": 3.0, "sodium_max": 150.0,
            "iron_max": rda["iron"] * 0.5, "vit_c_max": ref.TUL[group]["vit_c"] * 0.25,
            "vit_d_iu_max": ref.TUL[group]["vit_d"] * MAX_SHARE_OF_TUL}


def _solve(cands: List[Dict[str, Any]], fmt: Dict[str, Any], fmt_name: str, serving: float, group: str, budget: float,
           strategy: str, mushroom: bool, relax_budget: bool = False) -> Optional[List[Dict[str, Any]]]:
    n = len(cands)
    if not n:
        return None
    w, rda, lim = STRATEGIES[strategy], ref.RDA[group], _limits(group)
    per_g = {k: np.array([nutrient(c, k) / 100.0 for c in cands]) for k in NUTRIENTS}
    cost = np.array([float(c["cost_per_kg_inr"]) / 1000.0 for c in cands])
    money = max(1.0, budget - PROCESSING_COST_INR - PREMIX_COST_INR)

    obj = w["cost"] * cost / money - w["protein"] * per_g["protein"] / rda["protein"] - w["calcium"] * per_g["calcium"] / rda["calcium"]
    obj -= w["magnesium"] * per_g["magnesium"] / rda["magnesium"] + w["fibre"] * per_g["fibre"] / 30.0
    c = np.concatenate([obj, np.full(n, 0.002)])  # tiny charge per ingredient: prefer simpler recipes

    zeros = np.zeros(n)
    rows, lo, hi = [np.concatenate([np.ones(n), zeros])], [serving], [serving]

    def limit(vec: np.ndarray, low: float, high: float) -> None:
        rows.append(np.concatenate([vec, zeros]))
        lo.append(low)
        hi.append(high)

    limit(per_g["energy"], 0, lim["energy_max"])
    limit(per_g["added_sugar"], 0, lim["added_sugar_max"])
    limit(per_g["sat_fat"], 0, lim["sat_fat_max"])
    limit(per_g["sodium"], 0, lim["sodium_max"])
    limit(per_g["iron"], 0, lim["iron_max"])
    limit(per_g["vit_c"], 0, lim["vit_c_max"])
    limit(per_g["fat"], fmt["fat_min_pct"] / 100.0 * serving, np.inf)
    if not relax_budget:
        limit(cost, 0, budget - PROCESSING_COST_INR - PREMIX_COST_INR)
    kinds = [_selector(x) for x in cands]
    for sel, low, high in fmt["rules"]:
        limit(np.array([1.0 if k == sel else 0.0 for k in kinds]), low * serving / 100, high * serving / 100)

    ub = np.zeros(n)
    for i, x in enumerate(cands):
        cap = min(float(x.get("max_inclusion_pct") or 100), TASTE_CAPS.get(x["name"], 100.0))
        if fmt_name == "juice":
            cap = JUICE_CAPS.get(x["name"], cap)
        ub[i] = cap * serving / 100.0
        on, off = np.zeros(2 * n), np.zeros(2 * n)
        on[i], on[n + i] = 1.0, -ub[i]           # grams <= cap * used
        off[i], off[n + i] = 1.0, -MIN_GRAMS     # grams >= minimum * used
        rows += [on, off]
        lo += [-np.inf, 0.0]
        hi += [0.0, np.inf]
        if mushroom and x["name"] == MUSHROOM:
            limit(np.eye(n)[i], 0.02 * serving, ub[i])
    rows.append(np.concatenate([zeros, np.ones(n)]))
    lo.append(0)
    hi.append(MAX_INGREDIENTS)

    res = milp(c, constraints=LinearConstraint(np.array(rows), np.array(lo), np.array(hi)),
               integrality=np.concatenate([zeros, np.ones(n)]), bounds=Bounds(np.zeros(2 * n), np.concatenate([ub, np.ones(n)])),
               options={"time_limit": 5.0, "mip_rel_gap": 1e-4})
    if res.x is None:
        return None
    mix = [{**cands[i], "grams": round(float(res.x[i]), 1)} for i in range(n) if res.x[i] >= MIN_GRAMS / 2]
    mix.sort(key=lambda r: -r["grams"])
    mix[0]["grams"] = round(mix[0]["grams"] + serving - sum(r["grams"] for r in mix), 1)
    return mix


def _describe(mix: List[Dict[str, Any]], group: str, serving: float, fmt: Dict[str, Any], budget: float, pm: Dict[str, Any],
              allergens: List[str], strategy: str) -> Dict[str, Any]:
    """Recomputes everything from the rounded grams and re-checks every rule, independently of the solver."""
    totals = {k: sum(nutrient(r, k) * r["grams"] / 100.0 for r in mix) for k in NUTRIENTS}
    lim, rda, tul = _limits(group), ref.RDA[group], ref.TUL[group]
    natural_iu = (totals["vit_d2"] + totals["vit_d3"]) * ref.IU_PER_UG_VIT_D
    worst_iu = pm["added_iu"] + natural_iu
    cost = sum(r["grams"] * float(r["cost_per_kg_inr"]) / 1000.0 for r in mix) + PROCESSING_COST_INR + PREMIX_COST_INR
    leaked = {a for r in mix for a in normalize_allergens(r.get("allergens", []))} & set(allergens)
    total_g = sum(r["grams"] for r in mix)
    # The API offers 800 IU only above 70 years; its limit is then the National Academies' value, not the ICMR one.
    dose_limit = rda["vit_d"] if pm["label_iu"] <= rda["vit_d"] else NASEM_OVER_70_IU
    checks = [
        ("DOSE", pm["label_iu"] <= dose_limit, pm["label_iu"], dose_limit, "IU"),
        ("VITD_CEILING", worst_iu <= lim["vit_d_iu_max"], round(worst_iu), lim["vit_d_iu_max"], "IU"),
        ("SERVING", abs(total_g - serving) < 0.11, round(total_g, 1), serving, "g"),
        ("ENERGY", totals["energy"] <= lim["energy_max"] * 1.02, round(totals["energy"]), round(lim["energy_max"]), "kcal"),
        ("ADDED_SUGAR", totals["added_sugar"] <= lim["added_sugar_max"] + 0.1, round(totals["added_sugar"], 1), lim["added_sugar_max"], "g"),
        ("SAT_FAT", totals["sat_fat"] <= lim["sat_fat_max"] + 0.1, round(totals["sat_fat"], 1), lim["sat_fat_max"], "g"),
        ("SODIUM", totals["sodium"] <= lim["sodium_max"] * 1.02, round(totals["sodium"]), lim["sodium_max"], "mg"),
        ("FAT_CARRIER", totals["fat"] >= fmt["fat_min_pct"] / 100 * serving - 0.1, round(totals["fat"], 1), round(fmt["fat_min_pct"] / 100 * serving, 1), "g"),
        ("BUDGET", cost <= budget * 1.02, round(cost, 2), budget, "INR"),
        ("ALLERGENS", not leaked, len(leaked), 0, ""),
    ]
    return {
        "strategy": strategy,
        "ingredients": [{"name": r["name"], "local_names": r.get("local_names", {}), "category": r["category"], "grams_per_serving": r["grams"],
                         "pct_of_mix": round(r["grams"] / serving * 100, 1), "allergens": r.get("allergens", []),
                         "source_ref": r.get("source_ref"), "g_per_batch": round(r["grams"] * pm["batch_servings"], 1)} for r in mix],
        "nutrients": [{"key": k, "unit": u, "per_serving": round(totals[k], 2),
                       "pct_rda": round(totals[k] / rda[k] * 100) if rda.get(k) else None} for k, u in UNITS.items()],
        "vitamin_d": {**pm, "pct_rda": round(pm["label_iu"] / rda["vit_d"] * 100), "natural_iu_unverified": round(natural_iu),
                      "worst_case_iu": round(worst_iu), "tul_iu": tul["vit_d"], "pct_tul": round(worst_iu / tul["vit_d"] * 100)},
        "cost_per_serving_inr": round(cost, 2),
        "checks": [{"code": c_, "passed": bool(ok), "observed": o, "limit": lm, "unit": u} for c_, ok, o, lm, u in checks],
        "passed": all(ok for _, ok, *_ in checks),
    }


def design(ingredients: List[Dict[str, Any]], *, group: str, age: int, format_name: str, diet: str, allergens: Iterable[str],
           budget_inr: float, dose_iu: float, potency_iu_per_g: float = DEFAULT_POTENCY, overage_pct: float = DEFAULT_OVERAGE_PCT,
           batch_servings: int = 100, mushroom: bool = False) -> Dict[str, Any]:
    fmt = dict(FORMATS[format_name])
    if age < fmt["min_age"]:
        return {"options": [], "infeasible": {"code": "FORMAT_AGE", "min_age": fmt["min_age"]}}
    child = age <= 9
    serving = fmt["child_serving"] if child else fmt["serving"]
    codes = normalize_allergens(allergens)
    pool, _ = filter_candidate_ingredients(ingredients, diet, codes, {})
    if format_name == "milkshake" and not any(i["category"] == "dairy" for i in pool):
        fmt["rules"], fmt["fat_min_pct"] = DAIRY_FREE_SHAKE, 6.0
    kinds = {sel for sel, _, high in fmt["rules"] if high > 0}
    pool = [i for i in pool if not any(k in i["name"] for k in EXCLUDED)
            and (_selector(i) in kinds or (mushroom and i["name"] == MUSHROOM))]
    pm = premix(dose_iu, potency_iu_per_g, overage_pct, batch_servings)

    options: List[Dict[str, Any]] = []
    for strategy in STRATEGIES:
        mix = _solve(pool, fmt, format_name, serving, group, budget_inr, strategy, mushroom)
        if mix is None:
            continue
        option = _describe(mix, group, serving, fmt, budget_inr, pm, codes, strategy)
        recipe = {i["name"]: i["grams_per_serving"] for i in option["ingredients"]}
        same = any(sum(abs(recipe.get(k, 0) - o.get(k, 0)) for k in set(recipe) | set(o)) < 0.1 * serving
                   for o in ({i["name"]: i["grams_per_serving"] for i in x["ingredients"]} for x in options))
        if option["passed"] and not same:
            options.append(option)
    infeasible = None
    if not options:
        cheapest = _solve(pool, fmt, format_name, serving, group, budget_inr, "budget", mushroom, relax_budget=True)
        if cheapest is None:
            infeasible = {"code": "NO_RECIPE"}
        else:
            need = sum(r["grams"] * float(r["cost_per_kg_inr"]) / 1000 for r in cheapest) + PROCESSING_COST_INR + PREMIX_COST_INR
            infeasible = {"code": "BUDGET", "min_budget_inr": int(np.ceil(need))} if need > budget_inr else {"code": "NO_RECIPE"}
    return {"options": options, "infeasible": infeasible, "serving_g": serving,
            "liquid_ml": fmt["child_liquid_ml"] if child else fmt["liquid_ml"]}
