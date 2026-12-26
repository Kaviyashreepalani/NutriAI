"""Who may receive a vitamin D fortified food, and at what dose. Deterministic; runs before any recipe is made."""
from typing import Any, Dict, Iterable, List, Optional

from app.services.assessment import reference as ref
from app.services.assessment.evaluator import classify_vitamin_d

# Conditions in which extra vitamin D can raise blood calcium. Any of these needs a doctor's decision first.
CONDITIONS = ("kidney_disease", "kidney_stones", "high_calcium", "granulomatous_disease", "hyperparathyroidism", "high_dose_vitamin_d")
MIN_AGE = 1
OLDER_ADULT_AGE = 60
# ICMR-NIN 2020 has one adult RDA. 800 IU after 70 is the US National Academies' value, offered only as a labelled option.
NASEM_OVER_70_IU = 800


def dose_options(age: int) -> List[Dict[str, Any]]:
    options = [
        {"iu": int(ref.EAR_VIT_D_IU), "basis": "ear", "source": "ICMR-NIN 2020"},
        {"iu": 600, "basis": "rda", "source": "ICMR-NIN 2020"},
    ]
    if age > 70:
        options.append({"iu": NASEM_OVER_70_IU, "basis": "nasem_over_70", "source": "National Academies 2011"})
    return options


def default_dose(age: int) -> int:
    """Young children start at the EAR, because they often also receive vitamin D drops and fortified milk."""
    return int(ref.EAR_VIT_D_IU) if age <= 9 else 600


def assess(age: int, sex: str, status: str, vitd_ng_ml: Optional[float], calcium_mg_dl: Optional[float],
           conditions: Iterable[str]) -> Dict[str, Any]:
    group = ref.group_for(age, sex, status)
    findings: List[Dict[str, Any]] = []
    allowed = True

    def add(code: str, level: str, **params: Any) -> None:
        nonlocal allowed
        findings.append({"code": code, "level": level, "params": params})
        allowed = allowed and level != "blocked"

    if group is None:
        add("AGE", "blocked", min_age=MIN_AGE)
        return {"group": None, "status": "unknown", "allowed": False, "findings": findings}

    vd = classify_vitamin_d(vitd_ng_ml) if vitd_ng_ml is not None else "unknown"
    if vd == "deficient":
        add("DEFICIENT", "refer", value=vitd_ng_ml, cutoff=ref.VITD_DEFICIENT)
    elif vd == "insufficient":
        add("INSUFFICIENT", "caution", value=vitd_ng_ml, low=ref.VITD_DEFICIENT, high=ref.VITD_SUFFICIENT)
    elif vd == "sufficient":
        add("SUFFICIENT", "ok", value=vitd_ng_ml, cutoff=ref.VITD_SUFFICIENT)
    elif vd in ("high", "toxic"):
        add("HIGH", "blocked", value=vitd_ng_ml, cutoff=ref.VITD_HIGH)
    else:
        add("NOT_TESTED", "ok")
    if calcium_mg_dl is not None and calcium_mg_dl > ref.CALCIUM_HIGH:
        add("CALCIUM_HIGH", "blocked", value=calcium_mg_dl, cutoff=ref.CALCIUM_HIGH)
    if any(c in CONDITIONS for c in conditions):
        add("CONDITION", "blocked")
    if group in ("pregnant", "lactating"):
        add("PREGNANCY", "caution")
    if age <= 3:
        add("TODDLER", "caution")
    return {"group": group, "status": vd, "allowed": allowed, "findings": findings, "source": ref.VITD_SOURCE}
