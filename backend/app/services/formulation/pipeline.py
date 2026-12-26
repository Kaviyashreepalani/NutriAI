"""End-to-end deterministic formulation pipeline:

candidates (hard filters) -> LP options (3 strategies) -> independent validation ->
bioavailability estimate -> ranking -> machine-readable reasons.

Every number shown to a user comes out of this module. The LLM only rephrases these results.
"""
from typing import Any, Dict, Iterable, List, Optional

from app.services.assessment import reference as ref
from app.services.formulation.bioavailability import estimate_bioavailability
from app.services.formulation.candidates import filter_candidate_ingredients, normalize_allergens
from app.services.formulation.optimizer import Problem, generate_options
from app.services.formulation.ranking import rank_options
from app.services.formulation.validator import validate

DEFAULT_PROCESSING_COST_INR = 2.5


def _reasons(option: Dict[str, Any], targets: Dict[str, Any], allergens: List[str], diet: str, budget: float) -> List[Dict[str, Any]]:
    totals = option["validation"]["totals"]
    bio = option["bioavailability"]
    rda_iron = float(targets.get("rda_daily", {}).get("iron", 0) or 0)
    top_iron = max(option["ingredients"], key=lambda i: float((i.get("nutrients") or {}).get("iron", 0)) * i["grams_per_serving"])
    top_vitc = max(option["ingredients"], key=lambda i: float((i.get("nutrients") or {}).get("vit_c", 0)) * i["grams_per_serving"])
    reasons: List[Dict[str, Any]] = [
        {"code": "IRON_IN_RANGE", "params": {
            "iron_mg": round(totals["iron"], 1), "min": targets["iron_min_mg"], "max": targets["iron_max_mg"],
            "pct_rda": round(totals["iron"] / rda_iron * 100) if rda_iron else None}},
        {"code": "VITC_PAIRING", "params": {"vit_c_mg": round(totals["vit_c"], 1), "ratio": bio["vit_c_iron_molar_ratio"], "source": top_vitc["name"]}},
        {"code": "ABSORBABLE_IRON", "params": {"absorbable_mg": bio["absorbable_iron_mg"], "absorption_pct": bio["estimated_absorption_pct"]}},
        {"code": "TOP_IRON_SOURCE", "params": {"name": top_iron["name"]}},
        {"code": "HFSS_OK", "params": {"sugar_g": round(totals["added_sugar"], 1), "sat_fat_g": round(totals["sat_fat"], 1), "sodium_mg": round(totals["sodium"])}},
        {"code": "COST_WITHIN_BUDGET", "params": {"cost": option["validation"]["cost_per_serving_inr"], "budget": budget}},
        {"code": "DIET_COMPLIANT", "params": {"diet": diet}},
    ]
    if allergens:
        reasons.append({"code": "ALLERGENS_EXCLUDED", "params": {"allergens": allergens}})
    if targets.get("iron_dampened"):
        reasons.append({"code": "IRON_DAMPENED", "params": {}})
    if bio["high_phytate_matrix"]:
        reasons.append({"code": "HIGH_PHYTATE", "params": {"phytate_share_pct": bio["phytate_share_pct"]}})
    for c in option["validation"]["checks"]:
        if not c["hard"] and not c["passed"]:
            reasons.append({"code": "SOFT_GOAL_SHORT", "params": {"goal": c["code"], "observed": c["observed"], "target": c["limit"]}})
    return reasons


def _label_by_result(options: List[Dict[str, Any]]) -> None:
    """Names each recipe by what it turned out to be. The solver works on approximations, so the recipe it built for
    "budget" is not always the cheapest; the label shown to the user must be true of the final numbers."""
    if len(options) < 2:
        for o in options:
            o["strategy"] = "balanced"
        return
    cheapest = min(options, key=lambda o: o["validation"]["cost_per_serving_inr"])
    rest = [o for o in options if o is not cheapest]
    absorbed = max(rest, key=lambda o: o["bioavailability"]["absorbable_iron_mg"])
    for o in rest:
        o["strategy"] = "balanced"
    cheapest["strategy"] = "budget"
    if absorbed["bioavailability"]["absorbable_iron_mg"] > cheapest["bioavailability"]["absorbable_iron_mg"]:
        absorbed["strategy"] = "absorption"


def _run_once(
    ingredients: List[Dict[str, Any]],
    category: Dict[str, Any],
    targets: Dict[str, Any],
    diet_type: str,
    allergens: Iterable[str],
    budget_inr: float,
    disliked: Iterable[str] = (),
) -> Dict[str, Any]:
    template = category.get("format_template", {}) or {}
    serving = float(template.get("serving_size_g", 35.0))
    processing = float(template.get("processing_cost_inr", DEFAULT_PROCESSING_COST_INR))
    allergen_codes = normalize_allergens(allergens)

    candidates, exclusions = filter_candidate_ingredients(ingredients, diet_type, allergen_codes, template, disliked)
    problem = Problem(
        candidates=candidates,
        targets=targets,
        serving_g=serving,
        budget_inr=float(budget_inr),
        processing_cost_inr=processing,
        binder_min_pct=float(template.get("binder_min_pct", 0.0)),
        base_min_pct=float(template.get("base_min_pct", 25.0)),
    )
    result = generate_options(problem)

    validated: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    for opt in result["options"]:
        report = validate(opt["ingredients"], targets, serving, float(budget_inr), processing, allergen_codes, diet_type)
        opt["validation"] = report
        opt["bioavailability"] = estimate_bioavailability(opt["ingredients"], report["totals"])
        if report["passed"]:
            validated.append(opt)
        else:
            rejected.append({"strategy": opt["strategy"], "failed": [c["code"] for c in report["checks"] if c["hard"] and not c["passed"]]})

    _label_by_result(validated)
    ranked = rank_options(validated)
    for opt in ranked:
        opt["reasons"] = _reasons(opt, targets, allergen_codes, diet_type, float(budget_inr))
        opt["serving_size_g"] = serving
        opt["processing_cost_inr"] = processing

    infeasible: Optional[Dict[str, Any]] = result.get("infeasible")
    if not ranked and not infeasible:
        infeasible = {"code": "VALIDATION_FAILED", "message": "Candidate recipes did not pass the final safety validation.", "rejected": rejected}
    return {
        "options": ranked,
        "infeasible": infeasible,
        "candidate_count": len(candidates),
        "exclusions": exclusions,
        "rejected": rejected,
        "serving_size_g": serving,
        "targets": targets,
    }


def run_pipeline(
    ingredients: List[Dict[str, Any]],
    category: Dict[str, Any],
    targets: Dict[str, Any],
    diet_type: str,
    allergens: Iterable[str],
    budget_inr: float,
    disliked: Iterable[str] = (),
) -> Dict[str, Any]:
    """Runs the optimiser at the highest iron floor this format, diet and budget can hold.

    Tries each share in IRON_GOAL_SHARES of the daily RDA, highest first, and stops at the first one that still
    leaves three different recipes. Falls back to the safe minimum in `targets`. When the safety check has lowered
    the iron target on purpose (`iron_dampened`), the target is used exactly as given.
    """
    allergens, disliked = list(allergens or []), list(disliked or [])
    base = _run_once(ingredients, category, targets, diet_type, allergens, budget_inr, disliked)
    rda_iron = float(targets.get("rda_daily", {}).get("iron", 0) or 0)
    if targets.get("iron_dampened") or not rda_iron or not base["options"]:
        return base
    best = base
    for share in ref.IRON_GOAL_SHARES:
        floor = round(rda_iron * share, 2)
        if floor <= targets["iron_min_mg"] or floor > targets["iron_max_mg"]:
            continue
        raised = {**targets, "iron_min_mg": floor,
                  "vit_c_min_mg": max(targets["vit_c_min_mg"], round(ref.vit_c_mg_for_molar_ratio(floor), 1))}
        result = _run_once(ingredients, category, raised, diet_type, allergens, budget_inr, disliked)
        if len(result["options"]) >= 3:
            return result
        if len(result["options"]) > len(best["options"]):
            best = result
    return best
