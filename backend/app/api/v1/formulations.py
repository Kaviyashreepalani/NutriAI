import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user, get_owned, log_audit_event
from app.api.serializers import assessment as serialize_assessment
from app.api.serializers import product_name, recommendation
from app.api.v1.profile import load_preferences
from app.core.config import settings
from app.core.errors import AppException, BadRequestException, MedicalSafetyBlockedException, NotFoundException
from app.db.session import get_db
from app.services.assessment.evaluator import generation_allowed
from app.services.formulation.candidates import normalize_allergens
from app.services.formulation.pipeline import run_pipeline
from app.services.formulation.repository import build_formulation_rows, load_ingredients
from app.services.llm.explanations import build_facts, explain, template_explanation
from app.services.pdf.report_generator import generate_nutritional_pdf_report

router = APIRouter(tags=["formulations"])


class GenerateRequest(BaseModel):
    assessment_id: uuid.UUID
    format_slug: str = Field(pattern="^[a-z_]{2,32}$")
    budget_per_serving_inr: Optional[float] = Field(default=None, ge=5, le=200)
    diet_type: Optional[str] = Field(default=None, pattern="^(vegetarian|vegan|eggetarian|jain|non_vegetarian)$")
    allergens: Optional[List[str]] = None
    disliked_foods: Optional[List[str]] = None
    language: str = Field(default="en", pattern="^(en|ta|hi|te|ml)$")


async def _ingredient_rows(db: AsyncSession, formulation_id):
    return (await db.execute(
        select(models.FormulationIngredient, models.Ingredient)
        .join(models.Ingredient, models.FormulationIngredient.ingredient_id == models.Ingredient.id)
        .where(models.FormulationIngredient.formulation_id == formulation_id)
    )).all()


async def _rec_bundle(db: AsyncSession, rec: models.GeneratedRecommendation, detail: bool = True):
    f = await db.get(models.ProductFormulation, rec.formulation_id)
    cat = await db.get(models.ProductCategory, f.category_id)
    rows = await _ingredient_rows(db, f.id) if detail else None
    return recommendation(rec, f, cat, rows)


@router.post("/formulations/generate", status_code=status.HTTP_201_CREATED)
async def generate(payload: GenerateRequest, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    a = await get_owned(db, models.NutritionalAssessment, payload.assessment_id, current_user, "Assessment")
    if not generation_allowed(a.safety_status, settings.ALLOW_GENERATION_WITH_REFERRAL):
        blocking = [f for f in (a.findings or []) if f.get("severity") in ("blocked", "refer_to_doctor")]
        raise MedicalSafetyBlockedException("A doctor should review your results before any food product is suggested.", blocking)
    category = (await db.execute(select(models.ProductCategory).where(models.ProductCategory.slug == payload.format_slug))).scalar_one_or_none()
    if not category:
        raise BadRequestException("UNKNOWN_FORMAT", "Unknown product format.")

    prefs = await load_preferences(db, current_user.id)
    diet = payload.diet_type or prefs["diet_type"]
    allergens = normalize_allergens(payload.allergens if payload.allergens is not None else prefs["allergens"])
    disliked = payload.disliked_foods if payload.disliked_foods is not None else prefs["disliked_foods"]
    budget = float(payload.budget_per_serving_inr or prefs["budget_per_serving_inr"] or 30.0)
    targets = {k: v for k, v in (a.nutrient_targets or {}).items() if k != "_meta"}

    ingredients = await load_ingredients(db)
    result = await run_in_threadpool(run_pipeline, ingredients, {"format_template": category.format_template}, targets, diet, allergens, budget, disliked)
    if not result["options"]:
        inf = result["infeasible"] or {}
        raise AppException(422, inf.get("code", "INFEASIBLE"), inf.get("message", "No safe recipe found."),
                           {k: v for k, v in inf.items() if k not in ("code", "message")})

    targets = result["targets"]  # iron floor raised to what this format can hold
    created = []
    for idx, opt in enumerate(result["options"]):
        name = product_name(category.slug, opt)
        f, rows = build_formulation_rows(opt, category, targets, name, current_user.id, False, diet, allergens, "NAI")
        db.add(f)
        db.add_all(rows)
        facts = build_facts(name.get(payload.language) or name["en"], opt, targets, payload.language)
        if idx == 0:
            text, audit = await explain(facts, payload.language)
        else:
            text, audit = template_explanation(facts, payload.language), {"provider": "template"}
        rec = models.GeneratedRecommendation(user_id=current_user.id, assessment_id=a.id, formulation_id=f.id, rank=opt["rank"],
                                             why_selected=opt["reasons"], explanation_text={payload.language: text, "_audit": audit})
        db.add(rec)
        created.append(rec)
    await log_audit_event(db, current_user.id, "formulation_generated", "generated_recommendations", None,
                          {"format": category.slug, "options": len(created), "candidates": result["candidate_count"]}, commit=False)
    await db.commit()
    return {
        "assessment": serialize_assessment(a, settings.ALLOW_GENERATION_WITH_REFERRAL),
        "recommendations": [await _rec_bundle(db, r) for r in created],
        "pipeline": {"candidate_count": result["candidate_count"], "excluded": result["exclusions"], "rejected": result["rejected"]},
    }


@router.get("/recommendations")
async def list_recommendations(saved: bool = False, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    q = select(models.GeneratedRecommendation).where(models.GeneratedRecommendation.user_id == current_user.id)
    if saved:
        q = q.where(models.GeneratedRecommendation.saved.is_(True))
    recs = (await db.execute(q.order_by(desc(models.GeneratedRecommendation.generated_at), models.GeneratedRecommendation.rank).limit(60))).scalars().all()
    return [await _rec_bundle(db, r, detail=False) for r in recs]


@router.get("/recommendations/compare")
async def compare(ids: str = Query(..., max_length=200), current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        parsed = [uuid.UUID(s.strip()) for s in ids.split(",") if s.strip()]
    except ValueError:
        raise BadRequestException("INVALID_ID", "Invalid recommendation id.")
    if not 2 <= len(parsed) <= 3:
        raise BadRequestException("INVALID_ID_COUNT", "Choose 2 or 3 products to compare.")
    out = []
    for rid in parsed:
        rec = await get_owned(db, models.GeneratedRecommendation, rid, current_user, "Recommendation")
        out.append(await _rec_bundle(db, rec))
    return out


@router.get("/recommendations/{rec_id}")
async def get_recommendation(rec_id: uuid.UUID, language: Optional[str] = Query(default=None, pattern="^(en|ta|hi|te|ml)$"),
                             current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rec = await get_owned(db, models.GeneratedRecommendation, rec_id, current_user, "Recommendation")
    if language and language not in (rec.explanation_text or {}):
        # Explanation in a newly selected language: generate once and store.
        f = await db.get(models.ProductFormulation, rec.formulation_id)
        a = await db.get(models.NutritionalAssessment, rec.assessment_id)
        cat = await db.get(models.ProductCategory, f.category_id)
        rows = await _ingredient_rows(db, f.id)
        snap = f.constraints_snapshot or {}
        opt = {"serving_size_g": float(f.serving_size_g),
               "validation": {"totals": f.nutrient_results_per_serving, "cost_per_serving_inr": float(f.cost_per_serving_inr)},
               "bioavailability": f.bioavailability,
               "ingredients": [{"name": i.name, "local_names": i.local_names or {}, "grams_per_serving": float(fi.grams_per_serving),
                                "nutrients": snap.get("ingredient_nutrients", {}).get(str(i.id), {})} for fi, i in rows]}
        name = (f.product_name or {}).get(language) or (f.product_name or {}).get("en") or cat.slug
        targets = {k: v for k, v in (a.nutrient_targets or {}).items() if k != "_meta"}
        text, _ = await explain(build_facts(name, opt, targets, language), language)
        rec.explanation_text = {**(rec.explanation_text or {}), language: text}
        await db.commit()
    return await _rec_bundle(db, rec)


@router.post("/recommendations/{rec_id}/save")
async def toggle_save(rec_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rec = await get_owned(db, models.GeneratedRecommendation, rec_id, current_user, "Recommendation")
    rec.saved = not rec.saved
    await db.commit()
    return {"id": str(rec.id), "saved": rec.saved}


@router.get("/recommendations/{rec_id}/report.pdf")
async def pdf_report(rec_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rec = await get_owned(db, models.GeneratedRecommendation, rec_id, current_user, "Recommendation")
    bundle = await _rec_bundle(db, rec)
    a = await db.get(models.NutritionalAssessment, rec.assessment_id)
    pdf = await run_in_threadpool(generate_nutritional_pdf_report, bundle, serialize_assessment(a, settings.ALLOW_GENERATION_WITH_REFERRAL))
    code = bundle["formulation"]["code"]
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="NutriAI_{code}.pdf"'})


@router.get("/formulations/{formulation_id}")
async def get_formulation(formulation_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    f = await db.get(models.ProductFormulation, formulation_id)
    if not f or not (f.is_catalog or str(f.owner_user_id) == str(current_user.id)):
        raise NotFoundException("Formulation", formulation_id)
    cat = await db.get(models.ProductCategory, f.category_id)
    from app.api.serializers import formulation_detail
    return formulation_detail(f, cat, await _ingredient_rows(db, f.id))
