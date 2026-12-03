"""Transparent multi-criteria ranking of validated options (weights documented, no hidden model)."""
from typing import Any, Dict, List

WEIGHTS = {"absorbable_iron": 0.40, "cost": 0.25, "soft_goals": 0.20, "familiarity": 0.15}
FAMILIAR_CATEGORIES = ("cereal_millet", "pulse_legume", "sweetener_spice")


def _norm(values: List[float], higher_is_better: bool) -> List[float]:
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return [1.0] * len(values)
    return [((v - lo) / (hi - lo)) if higher_is_better else ((hi - v) / (hi - lo)) for v in values]


def rank_options(options: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not options:
        return []
    absorbable = [float(o["bioavailability"]["absorbable_iron_mg"]) for o in options]
    cost = [float(o["validation"]["cost_per_serving_inr"]) for o in options]
    soft = [sum(1 for c in o["validation"]["checks"] if not c["hard"] and c["passed"]) for o in options]
    familiar = [
        sum(i["pct_of_mix"] for i in o["ingredients"] if i.get("category") in FAMILIAR_CATEGORIES) for o in options
    ]
    n_abs, n_cost, n_soft, n_fam = _norm(absorbable, True), _norm(cost, False), _norm(soft, True), _norm(familiar, True)
    for i, o in enumerate(options):
        components = {
            "absorbable_iron": round(n_abs[i], 3),
            "cost": round(n_cost[i], 3),
            "soft_goals": round(n_soft[i], 3),
            "familiarity": round(n_fam[i], 3),
        }
        o["score"] = round(sum(WEIGHTS[k] * v for k, v in components.items()) * 100, 1)
        o["score_components"] = components
    options.sort(key=lambda o: -o["score"])
    for rank, o in enumerate(options, start=1):
        o["rank"] = rank
    return options
