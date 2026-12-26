"""Deterministic clinical-safety assessment.

Turns age, physiological status and (optional) lab values into:
  * a WHO-graded anaemia severity,
  * a likely nutritional pattern (iron deficiency, B12/folate, possible thalassaemia trait, inflammation),
  * a safety status that gates food-product generation,
  * per-serving nutrient targets derived from ICMR-NIN RDAs.

No LLM is involved. Every finding records the rule, the observed values and the threshold used,
so each decision can be audited and explained.
"""
from datetime import date
from typing import Any, Dict, List, Optional

from app.services.assessment import reference as ref

SEVERITY_ORDER = {"ok": 0, "caution": 1, "refer_to_doctor": 2, "blocked": 3}


def age_on(dob: date, today: Optional[date] = None) -> int:
    today = today or date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _escalate(current: str, new: str) -> str:
    return new if SEVERITY_ORDER[new] > SEVERITY_ORDER[current] else current


def classify_hb(hb: float, age: int, pregnancy_status: str) -> Dict[str, Any]:
    group, cut = ref.hb_cutoff_group(age, pregnancy_status)
    if hb >= cut["any"]:
        severity = "none"
    elif hb >= cut["mild"]:
        severity = "mild"
    elif hb >= cut["moderate"]:
        severity = "moderate"
    else:
        severity = "severe"
    return {"severity": severity, "group": group, "cutoffs": cut}


def classify_vitamin_d(value_ng_ml: float) -> str:
    """Serum 25(OH)D status: deficient / insufficient / sufficient / high / toxic."""
    if value_ng_ml < ref.VITD_DEFICIENT:
        return "deficient"
    if value_ng_ml < ref.VITD_SUFFICIENT:
        return "insufficient"
    if value_ng_ml <= ref.VITD_HIGH:
        return "sufficient"
    return "high" if value_ng_ml <= ref.VITD_TOXIC else "toxic"


def evaluate(
    age: int,
    pregnancy_status: str,
    lab_results: Dict[str, float],
) -> Dict[str, Any]:
    """Run the full assessment. lab_results keys are canonical parameter codes in canonical units."""
    findings: List[Dict[str, Any]] = []
    status = "ok"

    def add(rule_id: str, severity: str, message_key: str, detail: str, **extra: Any) -> None:
        nonlocal status
        findings.append({"rule_id": rule_id, "severity": severity, "message_key": message_key, "detail": detail, **extra})
        status = _escalate(status, severity)

    life_stage = ref.life_stage_for(age, pregnancy_status)
    if life_stage is None:
        add(
            "AGE_SCOPE",
            "blocked",
            "safety.age_out_of_scope",
            f"NutriAI is designed only for girls and women aged 10-49 years (age entered: {age}).",
            observed_value=age,
        )
        return _result(age, None, pregnancy_status, findings, status, [], {}, None, lab_results)

    is_pregnant = (pregnancy_status or "").startswith("pregnant")
    if is_pregnant or pregnancy_status == "lactating":
        add(
            "PREGNANCY_LACTATION",
            "caution",
            "safety.pregnancy_care",
            "During pregnancy and breastfeeding, iron-folic acid supplements prescribed through antenatal care "
            "remain essential. A food product can only complement that care.",
        )

    hb = lab_results.get("HB")
    ferritin = lab_results.get("FERRITIN")
    mcv = lab_results.get("MCV")
    rbc = lab_results.get("RBC")
    rdw = lab_results.get("RDW")
    tsat = lab_results.get("TSAT")
    crp = lab_results.get("CRP")
    b12 = lab_results.get("B12")
    folate = lab_results.get("FOLATE")
    vitd = lab_results.get("VITD")
    calcium = lab_results.get("CALCIUM")
    if tsat is None and lab_results.get("SERUM_IRON") and lab_results.get("TIBC"):
        # Transferrin saturation is defined as serum iron / TIBC, so use it when the lab did not print it.
        tsat = round(lab_results["SERUM_IRON"] / lab_results["TIBC"] * 100.0, 1)

    # ---- 1. Haemoglobin, WHO 2024 severity -------------------------------------------------
    anaemia = None
    if hb is not None:
        anaemia = classify_hb(hb, age, pregnancy_status)
        cut = anaemia["cutoffs"]
        sev = anaemia["severity"]
        if sev == "severe":
            add("HB_SEVERE", "blocked", "safety.hb_severe",
                f"Haemoglobin {hb} g/dL is in the severe range (below {cut['moderate']} g/dL). Please see a doctor "
                "promptly. A food product is not appropriate until a doctor has assessed you.",
                parameter="HB", observed_value=hb, threshold=cut["moderate"], source=ref.HB_SOURCE)
        elif sev == "moderate":
            add("HB_MODERATE", "refer_to_doctor", "safety.hb_moderate",
                f"Haemoglobin {hb} g/dL indicates moderate anaemia ({cut['moderate']}-{cut['mild'] - 0.1:.1f} g/dL). "
                "Please consult a doctor; treatment usually needs prescribed iron, not food alone.",
                parameter="HB", observed_value=hb, threshold=cut["mild"], source=ref.HB_SOURCE)
        elif sev == "mild":
            add("HB_MILD", "caution", "safety.hb_mild",
                f"Haemoglobin {hb} g/dL indicates mild anaemia ({cut['mild']}-{cut['any'] - 0.1:.1f} g/dL). "
                "Iron-rich food with vitamin C can help meet daily needs; recheck with your doctor.",
                parameter="HB", observed_value=hb, threshold=cut["any"], source=ref.HB_SOURCE)
        else:
            findings.append({"rule_id": "HB_NORMAL", "severity": "ok", "message_key": "safety.hb_normal",
                             "detail": f"Haemoglobin {hb} g/dL is at or above the WHO threshold ({cut['any']} g/dL).",
                             "parameter": "HB", "observed_value": hb, "threshold": cut["any"], "source": ref.HB_SOURCE})

    # ---- 2. Pattern recognition ------------------------------------------------------------
    patterns: List[str] = []
    inflammation = (crp is not None and crp > ref.CRP_INFLAMMATION)
    if inflammation:
        patterns.append("inflammation_possible")
        add("CRP_INFLAMMATION", "refer_to_doctor", "safety.inflammation",
            f"CRP {crp} mg/L suggests inflammation or infection, which also makes ferritin harder to interpret.",
            parameter="CRP", observed_value=crp, threshold=ref.CRP_INFLAMMATION)

    ferritin_cut = ref.FERRITIN_DEPLETED_INFLAMMATION if inflammation else ref.FERRITIN_DEPLETED
    iron_deficient = ferritin is not None and ferritin < ferritin_cut
    if iron_deficient:
        patterns.append("iron_deficiency")
        add("FERRITIN_LOW", "caution", "safety.ferritin_low",
            f"Ferritin {ferritin} ng/mL is below {ferritin_cut:.0f} ng/mL, which indicates low iron stores.",
            parameter="FERRITIN", observed_value=ferritin, threshold=ferritin_cut)
    elif tsat is not None and tsat < ref.TSAT_LOW and ferritin is None:
        patterns.append("iron_deficiency_possible")
        add("TSAT_LOW", "caution", "safety.tsat_low",
            f"Transferrin saturation {tsat}% is below {ref.TSAT_LOW:.0f}%, which supports low iron supply.",
            parameter="TSAT", observed_value=tsat, threshold=ref.TSAT_LOW)

    microcytic = mcv is not None and mcv < ref.MCV_MICROCYTIC
    if microcytic and not iron_deficient:
        mentzer = round(mcv / rbc, 1) if rbc else None
        ferritin_ok = ferritin is not None and ferritin >= ferritin_cut
        if mentzer is not None and mentzer < ref.MENTZER_THAL_TRAIT:
            patterns.append("thalassaemia_trait_possible")
            stores = ("and no sign of low iron stores can point to thalassaemia trait. Extra iron does not help this; "
                      if ferritin_ok else
                      "can point to thalassaemia trait, but iron stores were not measured. Please have ferritin checked too; ")
            add("THAL_TRAIT_PATTERN" if ferritin_ok else "THAL_TRAIT_NO_FERRITIN", "refer_to_doctor", "safety.thal_trait",
                f"Small red cells (MCV {mcv} fL) with a Mentzer index of {mentzer} (below 13) {stores}"
                "ask a doctor about an HbA2/electrophoresis test.",
                parameter="MCV", observed_value=mcv, mentzer_index=mentzer, threshold=ref.MENTZER_THAL_TRAIT)
        elif ferritin_ok or (ferritin is not None and ferritin > ref.FERRITIN_HIGH):
            patterns.append("non_iron_microcytosis")
            add("NON_IRON_MICROCYTOSIS", "refer_to_doctor", "safety.non_iron_pattern",
                f"Small red cells (MCV {mcv} fL) with adequate ferritin ({ferritin} ng/mL) suggest a cause other than iron "
                "deficiency (for example thalassaemia trait or chronic inflammation). Iron should not be pushed without a doctor's review.",
                parameter="MCV", observed_value=mcv, threshold=ref.MCV_MICROCYTIC)
        elif ferritin is None:
            patterns.append("microcytosis_unexplained")
            add("MICROCYTOSIS_NEEDS_FERRITIN", "caution", "safety.need_ferritin",
                f"Small red cells (MCV {mcv} fL). A ferritin test would show whether this is due to low iron.",
                parameter="MCV", observed_value=mcv, threshold=ref.MCV_MICROCYTIC)

    if ferritin is not None and ferritin > ref.FERRITIN_HIGH:
        add("FERRITIN_HIGH", "refer_to_doctor", "safety.ferritin_high",
            f"Ferritin {ferritin} ng/mL is above {ref.FERRITIN_HIGH:.0f} ng/mL. Iron-dense products are not advised "
            "until a doctor has reviewed this.",
            parameter="FERRITIN", observed_value=ferritin, threshold=ref.FERRITIN_HIGH)
        if "iron_overload_or_inflammation" not in patterns:
            patterns.append("iron_overload_or_inflammation")

    macrocytic = mcv is not None and mcv > ref.MCV_MACROCYTIC
    b12_low = b12 is not None and b12 < ref.B12_LOW
    folate_low = folate is not None and folate < ref.FOLATE_LOW
    if b12_low:
        patterns.append("b12_deficiency" if b12 < ref.B12_DEFICIENT else "b12_low")
        add("B12_LOW", "refer_to_doctor" if b12 < ref.B12_DEFICIENT else "caution", "safety.b12_low",
            f"Vitamin B12 {b12} pg/mL is below {ref.B12_LOW:.0f} pg/mL. Low B12 can itself cause anaemia; "
            "plant foods contain almost no B12, so a doctor may advise supplements.",
            parameter="B12", observed_value=b12, threshold=ref.B12_LOW)
    if folate_low:
        patterns.append("folate_deficiency" if folate < ref.FOLATE_DEFICIENT else "folate_low")
        add("FOLATE_LOW", "caution", "safety.folate_low",
            f"Folate {folate} ng/mL is below {ref.FOLATE_LOW:.0f} ng/mL. Folate-rich ingredients are prioritised.",
            parameter="FOLATE", observed_value=folate, threshold=ref.FOLATE_LOW)
    if macrocytic:
        patterns.append("macrocytosis")
        add("MACROCYTOSIS", "refer_to_doctor", "safety.macrocytosis",
            f"Large red cells (MCV {mcv} fL) often point to B12 or folate deficiency; please consult a doctor.",
            parameter="MCV", observed_value=mcv, threshold=ref.MCV_MACROCYTIC)

    # ---- 3. Vitamin D status ---------------------------------------------------------------
    if vitd is not None:
        vd = classify_vitamin_d(vitd)
        if vd == "deficient":
            patterns.append("vitamin_d_deficiency")
            add("VITD_DEFICIENT", "refer_to_doctor", "safety.vitd_deficient",
                f"Vitamin D (25-OH) {vitd} ng/mL is below {ref.VITD_DEFICIENT:.0f} ng/mL, which indicates deficiency. "
                "Deficiency is treated by a doctor; fortified food only helps maintain intake.",
                parameter="VITD", observed_value=vitd, threshold=ref.VITD_DEFICIENT, source=ref.VITD_SOURCE)
        elif vd == "insufficient":
            patterns.append("vitamin_d_insufficiency")
            add("VITD_INSUFFICIENT", "caution", "safety.vitd_insufficient",
                f"Vitamin D (25-OH) {vitd} ng/mL is between {ref.VITD_DEFICIENT:.0f} and {ref.VITD_SUFFICIENT:.0f} ng/mL, "
                "which is generally inadequate.",
                parameter="VITD", observed_value=vitd, threshold=ref.VITD_SUFFICIENT, source=ref.VITD_SOURCE)
        elif vd in ("high", "toxic"):
            patterns.append("vitamin_d_excess")
            add("VITD_HIGH", "refer_to_doctor", "safety.vitd_high",
                f"Vitamin D (25-OH) {vitd} ng/mL is above {ref.VITD_HIGH:.0f} ng/mL. Do not take vitamin D products "
                "until a doctor has reviewed this.",
                parameter="VITD", observed_value=vitd, threshold=ref.VITD_HIGH, source=ref.VITD_SOURCE)
        else:
            findings.append({"rule_id": "VITD_OK", "severity": "ok", "message_key": "safety.vitd_ok",
                             "detail": f"Vitamin D (25-OH) {vitd} ng/mL is in the adequate range.", "parameter": "VITD",
                             "observed_value": vitd, "threshold": ref.VITD_SUFFICIENT, "source": ref.VITD_SOURCE})
    if calcium is not None and calcium > ref.CALCIUM_HIGH:
        add("CALCIUM_HIGH", "refer_to_doctor", "safety.calcium_high",
            f"Serum calcium {calcium} mg/dL is above {ref.CALCIUM_HIGH} mg/dL. Please see a doctor before taking "
            "calcium or vitamin D.",
            parameter="CALCIUM", observed_value=calcium, threshold=ref.CALCIUM_HIGH)

    if rdw is not None and rdw > ref.RDW_HIGH and (iron_deficient or microcytic):
        findings.append({"rule_id": "RDW_HIGH", "severity": "ok", "message_key": "safety.rdw_high",
                         "detail": f"RDW {rdw}% is raised, consistent with a developing nutritional deficiency.",
                         "parameter": "RDW", "observed_value": rdw, "threshold": ref.RDW_HIGH})

    if not lab_results:
        findings.append({"rule_id": "NO_LABS", "severity": "ok", "message_key": "safety.no_labs",
                         "detail": "No lab values were provided, so targets are based on age and life stage only."})
    elif hb is None:
        findings.append({"rule_id": "NO_HB", "severity": "ok", "message_key": "safety.no_hb",
                         "detail": "No haemoglobin value was found; anaemia severity could not be graded."})

    targets = compute_targets(life_stage, patterns, pregnancy_status)
    return _result(age, life_stage, pregnancy_status, findings, status, patterns, targets, anaemia, lab_results)


def compute_targets(life_stage: str, patterns: List[str], pregnancy_status: str = "") -> Dict[str, Any]:
    rda = ref.rda_for(life_stage, pregnancy_status)
    share = ref.SERVING_SHARE
    dampen_iron = any(p in patterns for p in (
        "thalassaemia_trait_possible", "non_iron_microcytosis", "iron_overload_or_inflammation", "inflammation_possible"))
    iron_min = rda["iron"] * (share["iron_min_dampened"] if dampen_iron else share["iron_min"])
    iron_max = rda["iron"] * (share["iron_max_dampened"] if dampen_iron else share["iron_max"])
    folate_share = share["folate_min_low"] if any(p.startswith("folate") for p in patterns) or life_stage == "pregnant" else share["folate_min"]
    b12_share = share["b12_min_low"] if any(p.startswith("b12") for p in patterns) else share["b12_min"]
    return {
        "life_stage": life_stage,
        "rda_daily": dict(rda),
        "rda_verified": life_stage in ref.RDA_VERIFIED,
        "iron_min_mg": round(iron_min, 2),
        "iron_max_mg": round(iron_max, 2),
        "iron_dampened": dampen_iron,
        "vit_c_iron_molar_ratio_min": ref.TARGET_VITC_IRON_MOLAR_RATIO,
        "vit_c_min_mg": round(max(25.0, ref.vit_c_mg_for_molar_ratio(iron_min)), 1),
        "folate_min_ug": round(rda["folate"] * folate_share, 1),
        "b12_min_ug": round(rda["b12"] * b12_share, 2),
        "calcium_min_mg": round(rda["calcium"] * share["calcium_min"], 0),
        "protein_min_g": round(rda["protein"] * share["protein_min"], 1),
        "energy_min_kcal": round(rda["energy"] * share["energy_min"], 0),
        "energy_max_kcal": round(rda["energy"] * share["energy_max"], 0),
        **ref.HFSS_CAPS,
        "source": ref.RDA_SOURCE,
    }


def _result(age, life_stage, pregnancy_status, findings, status, patterns, targets, anaemia, labs) -> Dict[str, Any]:
    return {
        "rule_version": ref.RULE_VERSION,
        "age": age,
        "life_stage": life_stage,
        "pregnancy_status": pregnancy_status or "not_pregnant",
        "safety_status": status,
        "anaemia_severity": (anaemia or {}).get("severity", "unknown"),
        "hb_cutoff_group": (anaemia or {}).get("group"),
        "patterns": patterns,
        "findings": findings,
        "nutrient_targets": targets,
        "labs_used": labs,
    }


def generation_allowed(safety_status: str, allow_with_referral: bool) -> bool:
    if safety_status in ("ok", "caution"):
        return True
    if safety_status == "refer_to_doctor":
        return allow_with_referral
    return False
