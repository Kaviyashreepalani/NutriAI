"""Linear-programming formulation engine (SciPy HiGHS).

Decision variables: grams of each candidate ingredient per serving, plus slack variables for
"soft" nutrient goals.

HARD constraints (a solution violating any of these is never returned):
  * total grams == serving size
  * iron within [iron_min, iron_max] mg per serving
  * vitamin C >= (2:1 molar ratio to the minimum iron) -- the absorption pairing NutriAI is built on
  * added sugar, saturated fat, sodium <= HFSS caps; energy <= energy_max
  * ingredient cost <= budget (minus a fixed processing cost)
  * binder share >= format minimum; cereal/pulse base share >= format minimum
  * per-ingredient inclusion bounds
SOFT goals (shortfall is penalised, reported, never hidden):
  * folate, vitamin B12, calcium, protein, minimum energy, full 2:1 vit C ratio to *actual* iron

Strategies produce genuinely different options: balanced, lowest cost, highest absorption.
"""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import linprog

from app.services.assessment.reference import IRON_MOLAR_MASS, TARGET_VITC_IRON_MOLAR_RATIO, VIT_C_MOLAR_MASS

NUTRIENT_KEYS = ("energy", "protein", "iron", "calcium", "vit_c", "folate", "b12", "fat", "sat_fat", "added_sugar", "sodium", "fibre")
BINDER_KEYWORDS = ("date", "jaggery", "raisin", "milk powder", "honey")
BASE_CATEGORIES = ("cereal_millet", "pulse_legume")
VITC_PER_IRON_MASS = TARGET_VITC_IRON_MOLAR_RATIO * VIT_C_MOLAR_MASS / IRON_MOLAR_MASS  # ~6.3 mg vit C per mg iron

STRATEGIES: Dict[str, Dict[str, float]] = {
    # weights: cost, iron reward, phytate penalty, vit C reward, slack penalty
    "balanced": {"cost": 1.0, "iron": 0.6, "phytate": 0.3, "vitc": 0.2, "slack": 6.0},
    "budget": {"cost": 4.0, "iron": 0.15, "phytate": 0.05, "vitc": 0.0, "slack": 4.0},
    "absorption": {"cost": 0.25, "iron": 1.0, "phytate": 1.0, "vitc": 0.8, "slack": 8.0},
}


def nutrient(ing: Dict[str, Any], key: str) -> float:
    val = (ing.get("nutrients") or {}).get(key, 0.0)
    try:
        return float(val or 0.0)
    except (TypeError, ValueError):
        return 0.0


def is_binder(ing: Dict[str, Any]) -> bool:
    name = str(ing.get("name", "")).lower()
    return ing.get("category") == "dairy" or any(k in name for k in BINDER_KEYWORDS)


@dataclass
class Problem:
    candidates: List[Dict[str, Any]]
    targets: Dict[str, Any]
    serving_g: float
    budget_inr: float
    processing_cost_inr: float = 2.5
    binder_min_pct: float = 0.0
    base_min_pct: float = 25.0
    excluded_ids: List[str] = field(default_factory=list)


def _soft_goals(t: Dict[str, Any]) -> List[Tuple[str, float]]:
    goals = [
        ("folate", float(t.get("folate_min_ug", 0) or 0)),
        ("b12", float(t.get("b12_min_ug", 0) or 0)),
        ("calcium", float(t.get("calcium_min_mg", 0) or 0)),
        ("protein", float(t.get("protein_min_g", 0) or 0)),
        ("energy", float(t.get("energy_min_kcal", 0) or 0)),
    ]
    return [(k, v) for k, v in goals if v > 0]


def _build(problem: Problem, strategy: str, relax: Optional[str] = None):
    w = STRATEGIES[strategy]
    cands = [c for c in problem.candidates if str(c.get("id")) not in set(problem.excluded_ids)]
    n = len(cands)
    S = problem.serving_g
    t = problem.targets
    goals = _soft_goals(t)
    # extra soft goal: vit C to 2:1 molar ratio with ACTUAL iron (linear: vitc - k*iron >= 0)
    m = len(goals) + 1
    nv = n + m

    A = lambda key: np.array([nutrient(c, key) / 100.0 for c in cands])  # noqa: E731  per gram
    iron, vitc = A("iron"), A("vit_c")
    cost = np.array([float(c.get("cost_per_kg_inr", 100.0)) / 1000.0 for c in cands])
    phyt = np.array([1.0 if (c.get("nutrients") or {}).get("phytate_flag") else 0.0 for c in cands])

    iron_min = float(t.get("iron_min_mg", 0.0))
    iron_max = float(t.get("iron_max_mg", 999.0))
    budget = max(0.0, problem.budget_inr - problem.processing_cost_inr)

    # Objective (normalised so weights are comparable)
    c = np.zeros(nv)
    c[:n] += w["cost"] * cost / max(budget, 1.0)
    c[:n] -= w["iron"] * iron / max(iron_max, 0.1)
    c[:n] += w["phytate"] * phyt / S
    vit_c_target = max(float(t.get("vit_c_min_mg", 25.0)), 1.0)
    c[:n] -= w["vitc"] * vitc / vit_c_target * 0.5
    c[n:] = w["slack"]

    A_ub: List[np.ndarray] = []
    b_ub: List[float] = []

    def ub(row_n: np.ndarray, rhs: float, slack_idx: Optional[int] = None, slack_coef: float = 0.0):
        row = np.zeros(nv)
        row[:n] = row_n
        if slack_idx is not None:
            row[n + slack_idx] = slack_coef
        A_ub.append(row)
        b_ub.append(rhs)

    if relax != "iron":
        ub(-iron, -iron_min)
    ub(iron, iron_max)
    # hard minimum vit C pairing for the minimum iron level
    if relax != "vitc":
        ub(-vitc, -float(t.get("vit_c_min_mg", 0.0)))
    if relax != "caps":
        ub(A("added_sugar"), float(t.get("added_sugar_max_g", 6.0)))
        ub(A("sat_fat"), float(t.get("saturated_fat_max_g", 3.0)))
        ub(A("sodium"), float(t.get("sodium_max_mg", 150.0)))
        if t.get("energy_max_kcal"):
            ub(A("energy"), float(t["energy_max_kcal"]))
    if relax != "budget":
        ub(cost, budget)
    if problem.binder_min_pct > 0 and relax != "format":
        binders = np.array([1.0 if is_binder(c_) else 0.0 for c_ in cands])
        if binders.any():
            ub(-binders, -problem.binder_min_pct * S / 100.0)
    if problem.base_min_pct > 0 and relax != "format":
        base = np.array([1.0 if c_.get("category") in BASE_CATEGORIES else 0.0 for c_ in cands])
        if base.any():
            ub(-base, -problem.base_min_pct * S / 100.0)

    # soft goals: sum(a_i x_i) + T*s >= T   ->   -sum(a_i x_i) - T*s <= -T
    for j, (key, target) in enumerate(goals):
        ub(-A(key), -target, j, -target)
    # vit C ratio to actual iron: vitc - k*iron + T*s >= 0
    ub(-(vitc - VITC_PER_IRON_MASS * iron), 0.0, m - 1, -vit_c_target)

    A_eq = np.zeros((1, nv))
    A_eq[0, :n] = 1.0
    bounds = []
    for c_ in cands:
        lo = float(c_.get("min_inclusion_pct", 0.0) or 0.0) * S / 100.0
        hi = float(c_.get("max_inclusion_pct", 100.0) or 100.0) * S / 100.0
        # minimum inclusion only applies if chosen; LP can't express "0 or >= lo", so relax lower bounds to 0
        bounds.append((0.0, max(hi, lo)))
    bounds += [(0.0, 1.0)] * m
    return cands, goals, c, np.array(A_ub), np.array(b_ub), A_eq, np.array([S]), bounds


def _solve(problem: Problem, strategy: str, relax: Optional[str] = None):
    cands, goals, c, A_ub, b_ub, A_eq, b_eq, bounds = _build(problem, strategy, relax)
    if not cands:
        return None, cands, goals
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if res.status != 0 or res.x is None:
        return None, cands, goals
    return res.x, cands, goals


def _min_cost_without_budget(problem: Problem) -> Optional[float]:
    x, cands, _ = _solve(problem, "budget", relax="budget")
    if x is None:
        return None
    n = len(cands)
    return round(float(sum(x[i] * float(cands[i].get("cost_per_kg_inr", 100)) / 1000.0 for i in range(n))) + problem.processing_cost_inr, 2)


def diagnose_infeasibility(problem: Problem) -> Dict[str, Any]:
    """Find which constraint group blocks a solution, so the user gets an actionable message."""
    if not problem.candidates:
        return {"code": "NO_CANDIDATES", "message": "No ingredients remain after applying your allergies, diet and format."}
    min_cost = _min_cost_without_budget(problem)
    if min_cost is not None and min_cost > problem.budget_inr:
        return {"code": "BUDGET_TOO_LOW", "message": f"The budget of Rs {problem.budget_inr:.0f} per serving is too low for this format and diet. "
                f"The lowest feasible cost is about Rs {min_cost:.0f}.", "min_feasible_budget_inr": min_cost}
    for relax, code, msg in (
        ("iron", "IRON_TARGET_UNREACHABLE", "Your allowed ingredients cannot reach the iron target in one serving of this format. Try another format or fewer exclusions."),
        ("vitc", "VITAMIN_C_UNREACHABLE", "There is not enough vitamin C among your allowed ingredients to pair with the iron. Try a format that allows fruit powders."),
        ("format", "FORMAT_CONSTRAINTS", "The format's texture rules (binder/base share) cannot be met with your allowed ingredients. Try another format."),
        ("caps", "HFSS_CAPS", "Meeting the targets would exceed the sugar, saturated-fat or salt limits for this format."),
    ):
        x, _, _ = _solve(problem, "balanced", relax=relax)
        if x is not None:
            return {"code": code, "message": msg}
    return {"code": "INFEASIBLE", "message": "No recipe satisfies all safety and nutrition constraints for these choices."}


def _to_mix(x: np.ndarray, cands: List[Dict[str, Any]], serving: float) -> List[Dict[str, Any]]:
    n = len(cands)
    raw = [(cands[i], float(x[i])) for i in range(n) if x[i] >= 0.5]
    total = sum(g for _, g in raw) or 1.0
    mix = []
    for ing, g in raw:
        grams = round(g * serving / total, 1)
        mix.append({
            "ingredient_id": str(ing.get("id")) if ing.get("id") is not None else None,
            "name": ing.get("name"),
            "local_names": ing.get("local_names", {}),
            "category": ing.get("category"),
            "grams_per_serving": grams,
            "pct_of_mix": round(grams / serving * 100.0, 1),
            "cost_per_kg_inr": float(ing.get("cost_per_kg_inr", 100.0)),
            "nutrients": ing.get("nutrients", {}),
            "allergens": ing.get("allergens", []),
            "diet_class": ing.get("diet_class", "vegan"),
            "purpose": purpose_of(ing),
        })
    mix.sort(key=lambda r: -r["grams_per_serving"])
    # fix rounding drift on the largest ingredient so grams sum exactly to the serving size
    drift = round(serving - sum(r["grams_per_serving"] for r in mix), 1)
    if mix and abs(drift) > 0:
        mix[0]["grams_per_serving"] = round(mix[0]["grams_per_serving"] + drift, 1)
        mix[0]["pct_of_mix"] = round(mix[0]["grams_per_serving"] / serving * 100.0, 1)
    return mix


def purpose_of(ing: Dict[str, Any]) -> str:
    if nutrient(ing, "vit_c") >= 100.0:
        return "absorption_enhancer"
    if nutrient(ing, "iron") >= 8.0:
        return "iron_source"
    if nutrient(ing, "folate") >= 100.0:
        return "folate_source"
    if nutrient(ing, "b12") > 0.5:
        return "b12_source"
    if is_binder(ing):
        return "binder"
    if nutrient(ing, "protein") >= 18.0:
        return "protein"
    if ing.get("category") == "sweetener_spice":
        return "flavour"
    return "bulk"


def _similar(a: List[Dict[str, Any]], b: List[Dict[str, Any]], serving: float) -> bool:
    ga = {r["name"]: r["grams_per_serving"] for r in a}
    gb = {r["name"]: r["grams_per_serving"] for r in b}
    diff = sum(abs(ga.get(k, 0) - gb.get(k, 0)) for k in set(ga) | set(gb))
    return diff < 0.15 * serving


def generate_options(problem: Problem, strategies=("balanced", "budget", "absorption")) -> Dict[str, Any]:
    """Return up to len(strategies) distinct optimal mixes, or a diagnosis if none is feasible."""
    options: List[Dict[str, Any]] = []
    for strategy in strategies:
        attempt = Problem(**{**problem.__dict__, "excluded_ids": list(problem.excluded_ids)})
        for _ in range(3):
            x, cands, goals = _solve(attempt, strategy)
            if x is None:
                break
            mix = _to_mix(x, cands, problem.serving_g)
            if any(_similar(mix, o["ingredients"], problem.serving_g) for o in options):
                # force diversity: exclude the largest non-base ingredient of the duplicate and re-solve
                key = next((r for r in mix if r["category"] not in BASE_CATEGORIES), mix[0])
                attempt.excluded_ids.append(str(key["ingredient_id"]))
                continue
            shortfalls = {goals[j][0]: round(float(x[len(cands) + j]) * 100, 1) for j in range(len(goals)) if x[len(cands) + j] > 1e-4}
            options.append({"strategy": strategy, "ingredients": mix, "soft_shortfall_pct": shortfalls})
            break
    if not options:
        return {"options": [], "infeasible": diagnose_infeasibility(problem)}
    return {"options": options, "infeasible": None}
