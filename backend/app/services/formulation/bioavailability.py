"""Estimated absorbable (bioavailable) non-haem iron for a plant-based food matrix.

This is a transparent, rule-based *estimate*, not a measurement. It follows the qualitative findings of
Hallberg & Hulthén (2000), Teucher, Olivares & Cori (2004) and Hurrell & Egli (2010):
  * baseline non-haem iron absorption from mixed Indian vegetarian meals is low (~5%),
  * ascorbic acid improves absorption dose-dependently by vitamin C : iron MOLAR ratio
    (2:1 effective in low-phytate foods; 4:1 needed in high-phytate cereal / millet matrices),
  * phytate (cereals, millets, legumes, oilseeds) and polyphenols (cocoa, tea) inhibit absorption.
Factors are conservative and capped. Results must be validated by in-vitro / clinical studies.
"""
from typing import Any, Dict, List

from app.services.assessment.reference import molar_ratio

RULE_VERSION = "bioav-2026.12"
BASELINE_ABSORPTION = 0.05
MAX_ABSORPTION = 0.20
POLYPHENOL_KEYWORDS = ("cocoa", "tea", "coffee")


def _enhancement(ratio: float, high_phytate: bool) -> float:
    """Multiplier from the vitamin C : iron molar ratio. High-phytate matrices need double the ratio."""
    effective = ratio / 2.0 if high_phytate else ratio
    if effective >= 4.0:
        return 3.0
    if effective >= 2.0:
        return 2.5
    if effective >= 1.0:
        return 1.7
    if effective >= 0.5:
        return 1.3
    return 1.0


def estimate_bioavailability(ingredients: List[Dict[str, Any]], totals: Dict[str, float]) -> Dict[str, Any]:
    iron = float(totals.get("iron", 0.0))
    vit_c = float(totals.get("vit_c", 0.0))
    serving = sum(float(i.get("grams_per_serving", 0.0)) for i in ingredients) or 1.0

    phytate_g = sum(
        float(i.get("grams_per_serving", 0.0))
        for i in ingredients
        if (i.get("nutrients") or {}).get("phytate_flag")
    )
    phytate_share = phytate_g / serving
    high_phytate = phytate_share >= 0.30
    polyphenol_g = sum(
        float(i.get("grams_per_serving", 0.0))
        for i in ingredients
        if any(k in str(i.get("name", "")).lower() for k in POLYPHENOL_KEYWORDS)
    )

    ratio = molar_ratio(vit_c, iron)
    enhancement = _enhancement(ratio, high_phytate)
    phytate_factor = 1.0 - min(0.5, phytate_share * 0.6)  # up to -50% at very high phytate share
    if enhancement >= 2.5:
        # adequate ascorbic acid largely counteracts phytate inhibition
        phytate_factor = 1.0 - (1.0 - phytate_factor) * 0.4
    polyphenol_factor = 0.8 if polyphenol_g >= 2.0 else 1.0

    absorption = min(MAX_ABSORPTION, BASELINE_ABSORPTION * enhancement * phytate_factor * polyphenol_factor)
    absorbable = iron * absorption

    return {
        "rule_version": RULE_VERSION,
        "total_iron_mg": round(iron, 2),
        "total_vit_c_mg": round(vit_c, 1),
        "vit_c_iron_molar_ratio": round(ratio, 2),
        "high_phytate_matrix": high_phytate,
        "phytate_share_pct": round(phytate_share * 100, 1),
        "enhancement_factor": enhancement,
        "phytate_factor": round(phytate_factor, 2),
        "polyphenol_factor": polyphenol_factor,
        "estimated_absorption_pct": round(absorption * 100, 1),
        "absorbable_iron_mg": round(absorbable, 2),
        "is_estimate": True,
    }
