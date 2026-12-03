"""Single place that turns DB rows into API JSON, so every screen sees the same shapes."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import app.db.models as models
from app.services.ocr.normalizer import PARAMETER_DEFINITIONS

FORMAT_SHORT = {
    "bars": {"en": "Bar", "ta": "பார்", "hi": "बार", "te": "బార్", "ml": "ബാർ"},
    "laddoos": {"en": "Laddoo", "ta": "லட்டு", "hi": "लड्डू", "te": "లడ్డూ", "ml": "ലഡ്ഡു"},
    "breakfast_mix": {"en": "Breakfast Mix", "ta": "காலை உணவு கலவை", "hi": "नाश्ता मिक्स", "te": "అల్పాహార మిశ్రమం", "ml": "പ്രഭാത മിക്സ്"},
    "beverage_mix": {"en": "Drink Mix", "ta": "பானக் கலவை", "hi": "ड्रिंक मिक्स", "te": "పానీయ మిశ్రమం", "ml": "പാനീയ മിക്സ്"},
    "chikkis": {"en": "Chikki", "ta": "கடலை மிட்டாய்", "hi": "चिक्की", "te": "చిక్కీ", "ml": "ചിക്കി"},
}
LANGS = ("en", "ta", "hi", "te", "ml")


def num(v: Any, digits: int = 2) -> Optional[float]:
    if v is None:
        return None
    return round(float(v), digits)


def iso(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return str(v)


def short_name(ing: Dict[str, Any], lang: str) -> str:
    local = (ing.get("local_names") or {}).get(lang)
    if lang != "en" and local:
        return local.split(" (")[0]
    name = ing["name"]
    if "(" in name:  # "Garden Cress Seeds (Halim / Aliv)" -> "Garden Cress"
        name = name.split(" (")[0]
    for drop in ("Dehydrated ", "Roasted ", "Sprouted ", " Powder", " Seeds", " Fruit", " Flour", " (Defatted)", " Leaf"):
        name = name.replace(drop, "")
    return name.strip()


def product_name(slug: str, option: Dict[str, Any]) -> Dict[str, str]:
    ings = option["ingredients"]
    iron_src = max(ings, key=lambda i: float((i.get("nutrients") or {}).get("iron", 0)) * i["grams_per_serving"])
    vitc_src = max(ings, key=lambda i: float((i.get("nutrients") or {}).get("vit_c", 0)) * i["grams_per_serving"])
    out = {}
    for lang in LANGS:
        fmt = FORMAT_SHORT.get(slug, {}).get(lang, slug)
        a, b = short_name(iron_src, lang), short_name(vitc_src, lang)
        out[lang] = f"{a} & {b} {fmt}" if a != b else f"{a} {fmt}"
    return out


def user_session(user: models.User, profile: Optional[models.UserProfile]) -> Dict[str, Any]:
    age = user.age
    return {
        "id": str(user.id),
        "email": user.email,
        "role": user.role,
        "full_name": profile.full_name if profile else user.email.split("@")[0],
        "date_of_birth": iso(user.date_of_birth),
        "age": age,
        "preferred_language": user.preferred_language,
        "requires_guardian_consent": age < 18,
        "guardian_consent_granted": user.guardian_consent_id is not None,
        "profile_completion_pct": profile.profile_completion_pct if profile else 0,
    }


def lab_result(row: models.ExtractedLabResult, code: Optional[str]) -> Dict[str, Any]:
    meta = PARAMETER_DEFINITIONS.get(code or "", {})
    return {
        "id": str(row.id),
        "parameter_code": code,
        "raw_name": row.raw_name,
        "raw_value": row.raw_value,
        "value": num(row.value_numeric),
        "unit": row.unit,
        "canonical_value": num(row.canonical_value),
        "canonical_unit": meta.get("canonical_unit"),
        "ref_low": num(row.ref_low),
        "ref_high": num(row.ref_high),
        "flag": row.flag,
        "confidence": num(row.ocr_confidence, 3),
        "needs_review": row.needs_review,
        "user_corrected": row.user_corrected,
        "original_value": row.original_ocr_value,
        "allowed_units": list(meta.get("allowed_units", {}).keys()),
    }


def report_summary(r: models.UploadedReport, results: List[models.ExtractedLabResult]) -> Dict[str, Any]:
    return {
        "id": str(r.id),
        "original_filename": r.original_filename,
        "mime_type": r.mime_type,
        "size_bytes": r.size_bytes,
        "report_date": iso(r.report_date),
        "lab_name": r.lab_name,
        "status": r.ocr_status,
        "engine": r.ocr_engine,
        "uploaded_at": iso(r.created_at),
        "results_count": len(results),
        "needs_review_count": sum(1 for x in results if x.needs_review),
        "warnings": (r.raw_ocr or {}).get("warnings", []),
    }


def assessment(a: models.NutritionalAssessment, allow_with_referral: bool) -> Dict[str, Any]:
    from app.services.assessment.evaluator import generation_allowed

    snap = a.nutrient_targets or {}
    meta = (snap.get("_meta") or {}) if isinstance(snap, dict) else {}
    targets = {k: v for k, v in snap.items() if k != "_meta"}
    return {
        "id": str(a.id),
        "report_id": str(a.report_id) if a.report_id else None,
        "created_at": iso(a.created_at),
        "age": num(a.age_years_at_assessment, 0),
        "life_stage": a.life_stage,
        "pregnancy_status": meta.get("pregnancy_status", "not_pregnant"),
        "safety_status": a.safety_status,
        "anaemia_severity": meta.get("anaemia_severity", "unknown"),
        "hb_cutoff_group": meta.get("hb_cutoff_group"),
        "patterns": meta.get("patterns", []),
        "labs_used": meta.get("labs_used", {}),
        "findings": a.findings or [],
        "nutrient_targets": targets,
        "rule_version": a.reference_set_version,
        "generation_allowed": generation_allowed(a.safety_status, allow_with_referral),
    }


def formulation_card(f: models.ProductFormulation, category: models.ProductCategory) -> Dict[str, Any]:
    totals = f.nutrient_results_per_serving or {}
    return {
        "id": str(f.id),
        "code": f.formulation_code,
        "name": f.product_name or {"en": (category.name or {}).get("en", category.slug)},
        "format": {"slug": category.slug, "name": category.name},
        "strategy": f.strategy,
        "serving_size_g": num(f.serving_size_g, 1),
        "cost_per_serving_inr": num(f.cost_per_serving_inr),
        "cost_per_pack_inr": num(f.cost_per_pack_inr),
        "pack_size_servings": f.pack_size_servings,
        "iron_mg": num(totals.get("iron"), 1),
        "vit_c_mg": num(totals.get("vit_c"), 1),
        "absorbable_iron_mg": num((f.bioavailability or {}).get("absorbable_iron_mg"), 2),
        "is_catalog": f.is_catalog,
        "validation_status": f.validation_status,
        "created_at": iso(f.created_at),
    }


def formulation_detail(
    f: models.ProductFormulation,
    category: models.ProductCategory,
    ingredient_rows: List[Any],
) -> Dict[str, Any]:
    card = formulation_card(f, category)
    snap = f.constraints_snapshot or {}
    ings = []
    for fi, ing in ingredient_rows:
        nutrients = snap.get("ingredient_nutrients", {}).get(str(ing.id), {})
        g = float(fi.grams_per_serving)
        ings.append({
            "ingredient_id": str(ing.id),
            "name": ing.name,
            "local_names": ing.local_names or {},
            "category": ing.category,
            "grams_per_serving": num(g, 1),
            "pct_of_mix": num(fi.pct_of_mix, 1),
            "purpose": fi.purpose,
            "iron_mg": num(float(nutrients.get("iron", 0)) * g / 100, 2),
            "vit_c_mg": num(float(nutrients.get("vit_c", 0)) * g / 100, 1),
            "cost_inr": num(float(ing.cost_per_kg_inr) * g / 1000, 2),
            "allergens": list(ing.allergens or []),
            "data_status": ing.data_status,
        })
    ings.sort(key=lambda r: -r["grams_per_serving"])
    totals = f.nutrient_results_per_serving or {}
    serving = float(f.serving_size_g)
    rda = (snap.get("targets") or {}).get("rda_daily", {})
    nutrient_rows = []
    for key, unit, label in (
        ("energy", "kcal", "energy"), ("protein", "g", "protein"), ("iron", "mg", "iron"), ("vit_c", "mg", "vit_c"),
        ("folate", "µg", "folate"), ("b12", "µg", "b12"), ("calcium", "mg", "calcium"), ("fat", "g", "fat"),
        ("sat_fat", "g", "sat_fat"), ("added_sugar", "g", "added_sugar"), ("sodium", "mg", "sodium"),
    ):
        val = float(totals.get(key, 0.0))
        nutrient_rows.append({
            "key": label, "unit": unit,
            "per_serving": round(val, 2),
            "per_100g": round(val / serving * 100, 2) if serving else None,
            "pct_rda": round(val / float(rda[key]) * 100) if rda.get(key) else None,
        })
    return {
        **card,
        "ingredients": ings,
        "nutrients": nutrient_rows,
        "bioavailability": f.bioavailability or {},
        "validation": f.validation_report or {},
        "targets": snap.get("targets", {}),
        "excluded_allergens": snap.get("allergens", []),
        "diet_type": snap.get("diet_type"),
        "preparation_instructions": f.preparation_instructions or {},
        "storage_instructions": f.storage_instructions or {},
        "data_notice": "computed_estimate",
    }


def recommendation(rec: models.GeneratedRecommendation, f: models.ProductFormulation, category: models.ProductCategory,
                   ingredient_rows: Optional[List[Any]] = None) -> Dict[str, Any]:
    base = formulation_detail(f, category, ingredient_rows) if ingredient_rows is not None else formulation_card(f, category)
    return {
        "id": str(rec.id),
        "assessment_id": str(rec.assessment_id),
        "rank": rec.rank,
        "saved": rec.saved,
        "generated_at": iso(rec.generated_at),
        "reasons": rec.why_selected or [],
        "explanation": rec.explanation_text or {},
        "formulation": base,
    }


def order(o: models.Order, items: List[models.OrderItem], events: List[models.OrderStatusEvent]) -> Dict[str, Any]:
    return {
        "id": str(o.id),
        "order_number": o.order_number,
        "status": o.status,
        "subtotal": num(o.subtotal),
        "delivery_fee": num(o.delivery_fee),
        "total": num(o.total),
        "shipping_address": o.shipping_address,
        "payment_mode": o.payment_mode,
        "is_prototype": o.is_prototype,
        "created_at": iso(o.created_at),
        "items": [{"id": str(i.id), "formulation_id": str(i.formulation_id), "product_name": i.product_name,
                   "unit_price": num(i.unit_price), "quantity": i.quantity, "total_price": num(i.total_price)} for i in items],
        "events": [{"status": e.status, "note": e.note, "at": iso(e.created_at)} for e in events],
    }


def to_jsonable(v: Any) -> Any:
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, dict):
        return {k: to_jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [to_jsonable(x) for x in v]
    return v
