"""Arithmetic cross-checks between values on the same report.

Red-cell indices are defined by formulas, so a misread digit breaks them. When values that must agree
do not, every value involved is sent back to the user for review; nothing is silently corrected.
"""
from typing import Any, Dict, List

TOLERANCE = 0.10  # 10 %: covers analyser rounding, but not a shifted decimal point or a swapped digit


def _checks(v: Dict[str, float]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []

    def compare(code: str, params: tuple, printed: float, computed: float) -> None:
        if computed > 0:
            out.append({"code": code, "parameters": list(params), "printed": round(printed, 2), "computed": round(computed, 2),
                        "ok": abs(printed - computed) <= TOLERANCE * computed})

    if all(k in v for k in ("HB", "MCH", "RBC")):
        compare("MCH_FORMULA", ("HB", "RBC", "MCH"), v["MCH"], v["HB"] * 10 / v["RBC"])
    if all(k in v for k in ("MCH", "MCV", "MCHC")):
        compare("MCHC_FORMULA", ("MCH", "MCV", "MCHC"), v["MCHC"], v["MCH"] / v["MCV"] * 100)
    if all(k in v for k in ("SERUM_IRON", "TIBC", "TSAT")):
        compare("TSAT_FORMULA", ("SERUM_IRON", "TIBC", "TSAT"), v["TSAT"], v["SERUM_IRON"] / v["TIBC"] * 100)
    if "SERUM_IRON" in v and "TIBC" in v and v["SERUM_IRON"] > v["TIBC"]:
        out.append({"code": "IRON_ABOVE_TIBC", "parameters": ["SERUM_IRON", "TIBC"], "printed": v["SERUM_IRON"],
                    "computed": v["TIBC"], "ok": False})
    return out


def apply_consistency_checks(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flags inconsistent rows in place and returns all checks that could be run."""
    values = {r["parameter_code"]: float(r["canonical_value"]) for r in results if r.get("canonical_value")}
    checks = _checks(values)
    suspect = {p for c in checks if not c["ok"] for p in c["parameters"]}
    for r in results:
        if r["parameter_code"] in suspect:
            r["needs_review"] = True
    return checks
