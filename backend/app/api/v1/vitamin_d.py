"""Vitamin D: public reference facts, and a designer for fortified foods (age 1 year and above)."""
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Response, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user, get_owned, log_audit_event
from app.api.serializers import iso
from app.api.v1.profile import load_preferences
from app.core.errors import AppException, BadRequestException
from app.db.session import get_db
from app.services.assessment import reference as ref
from app.services.formulation.repository import load_ingredients
from app.services.ocr.normalizer import PARAMETER_DEFINITIONS, is_value_plausible
from app.services.pdf.vitamin_d_report import generate_vitamin_d_pdf
from app.services.vitamin_d import engine, safety

router = APIRouter(tags=["vitamin-d"])

CNNS = "Comprehensive National Nutrition Survey (CNNS) 2016-18, India"
PREVALENCE = [
    {"key": "age_1_4", "value": 13.7}, {"key": "age_5_9", "value": 18.2}, {"key": "age_10_19", "value": 23.9},
    {"key": "girls_10_19", "value": 34.3}, {"key": "boys_10_19", "value": 13.8},
]


class DesignRequest(BaseModel):
    for_self: bool = False
    age: int = Field(ge=1, le=110)
    sex: str = Field(pattern="^(female|male)$")
    status: str = Field(default="not_pregnant", pattern="^(not_pregnant|pregnant|lactating)$")
    vitd_ng_ml: Optional[float] = None
    calcium_mg_dl: Optional[float] = None
    conditions: List[str] = Field(default_factory=list, max_length=10)
    format: str = Field(pattern="^(milkshake|laddoo|juice)$")
    diet_type: str = Field(default="vegetarian", pattern="^(vegetarian|vegan|eggetarian|jain|non_vegetarian)$")
    allergens: List[str] = Field(default_factory=list, max_length=10)
    budget_inr: float = Field(default=20, ge=5, le=200)
    dose_iu: Optional[int] = None
    potency_iu_per_g: float = Field(default=engine.DEFAULT_POTENCY, ge=40_000, le=1_000_000)
    overage_pct: float = Field(default=engine.DEFAULT_OVERAGE_PCT, ge=0, le=30)
    batch_servings: int = Field(default=100, ge=10, le=10_000)
    include_mushroom: bool = False

    @field_validator("conditions")
    @classmethod
    def known_conditions(cls, v: List[str]) -> List[str]:
        if any(c not in safety.CONDITIONS for c in v):
            raise ValueError("Unknown health condition.")
        return sorted(set(v))


def _check_lab(code: str, value: Optional[float]) -> None:
    if value is not None and not is_value_plausible(code, value):
        meta = PARAMETER_DEFINITIONS[code]
        raise BadRequestException("IMPLAUSIBLE_VALUE", f"{code} value looks wrong. Please check it.",
                                  {"parameter": code, "min": meta["plausible_min"], "max": meta["plausible_max"], "unit": meta["canonical_unit"]})


def _view(d: models.VitaminDDesign) -> Dict[str, Any]:
    return {"id": str(d.id), "created_at": iso(d.created_at), "format": d.format_slug, "dose_iu": d.dose_iu,
            "request": d.request, "rule_version": d.rule_version, **d.result}


@router.get("/public/vitamin-d")
async def facts():
    groups = ("child_1_3", "child_4_6", "child_7_9", "girl_10_12", "man", "woman", "pregnant", "lactating")
    return {
        "requirements": [{"group": g, "ear_iu": ref.EAR_VIT_D_IU, "rda_iu": ref.RDA[g]["vit_d"], "tul_iu": ref.TUL[g]["vit_d"]} for g in groups],
        "requirements_source": ref.RDA_SOURCE,
        "cutoffs": {"deficient": ref.VITD_DEFICIENT, "sufficient": ref.VITD_SUFFICIENT, "high": ref.VITD_HIGH, "source": ref.VITD_SOURCE},
        "prevalence": {"items": PREVALENCE, "source": CNNS, "definition": "Serum 25(OH)D below 12 ng/mL"},
    }


@router.get("/vitamin-d/context")
async def context(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Values already known about the signed-in user, to prefill the form."""
    a = (await db.execute(select(models.NutritionalAssessment).where(models.NutritionalAssessment.user_id == current_user.id)
                          .order_by(desc(models.NutritionalAssessment.created_at)).limit(1))).scalar_one_or_none()
    labs = ((a.nutrient_targets or {}).get("_meta", {}).get("labs_used") or {}) if a else {}
    prefs = await load_preferences(db, current_user.id)
    preg = prefs["pregnancy_status"]
    return {"age": current_user.age, "sex": "female", "status": "pregnant" if preg.startswith("pregnant") else preg,
            "vitd_ng_ml": labs.get("VITD"), "calcium_mg_dl": labs.get("CALCIUM"), "labs_at": iso(a.created_at) if a and labs else None,
            "diet_type": prefs["diet_type"], "allergens": prefs["allergens"], "budget_inr": prefs["budget_per_serving_inr"]}


@router.post("/vitamin-d/design", status_code=status.HTTP_201_CREATED)
async def create_design(payload: DesignRequest, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    _check_lab("VITD", payload.vitd_ng_ml)
    _check_lab("CALCIUM", payload.calcium_mg_dl)
    check = safety.assess(payload.age, payload.sex, payload.status, payload.vitd_ng_ml, payload.calcium_mg_dl, payload.conditions)
    if not check["allowed"]:
        raise AppException(422, "VITD_SAFETY_BLOCKED", "A doctor should review this before any vitamin D product is used.",
                           {"findings": check["findings"]})
    doses = safety.dose_options(payload.age)
    dose = payload.dose_iu or safety.default_dose(payload.age)
    if dose not in {d["iu"] for d in doses}:
        raise BadRequestException("DOSE_NOT_ALLOWED", "This dose is not available for this age.", {"allowed": [d["iu"] for d in doses]})

    result = await run_in_threadpool(
        engine.design, await load_ingredients(db), group=check["group"], age=payload.age, format_name=payload.format,
        diet=payload.diet_type, allergens=payload.allergens, budget_inr=payload.budget_inr, dose_iu=dose,
        potency_iu_per_g=payload.potency_iu_per_g, overage_pct=payload.overage_pct, batch_servings=payload.batch_servings,
        mushroom=payload.include_mushroom)
    if not result["options"]:
        inf = result["infeasible"]
        raise AppException(422, f"VITD_{inf['code']}", "No recipe meets every limit with these choices.",
                           {k: v for k, v in inf.items() if k != "code"})
    result.pop("infeasible")
    d = models.VitaminDDesign(
        user_id=current_user.id, format_slug=payload.format, dose_iu=dose, request=payload.model_dump(), rule_version=ref.RULE_VERSION,
        result={"assessment": check, "dose": next(x for x in doses if x["iu"] == dose), **result})
    db.add(d)
    await db.flush()
    await log_audit_event(db, current_user.id, "vitamin_d_design", "vitamin_d_designs", str(d.id), {"format": payload.format}, commit=False)
    await db.commit()
    return _view(d)


@router.get("/vitamin-d/designs")
async def list_designs(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.VitaminDDesign).where(models.VitaminDDesign.user_id == current_user.id)
                             .order_by(desc(models.VitaminDDesign.created_at)).limit(50))).scalars().all()
    return [{"id": str(d.id), "created_at": iso(d.created_at), "format": d.format_slug, "dose_iu": d.dose_iu,
             "age": d.request.get("age"), "sex": d.request.get("sex"), "for_self": d.request.get("for_self", False),
             "status": d.result["assessment"]["status"], "cost_per_serving_inr": d.result["options"][0]["cost_per_serving_inr"]} for d in rows]


@router.get("/vitamin-d/designs/{design_id}")
async def get_design(design_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return _view(await get_owned(db, models.VitaminDDesign, design_id, current_user, "Design"))


@router.delete("/vitamin-d/designs/{design_id}", status_code=204)
async def delete_design(design_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.delete(await get_owned(db, models.VitaminDDesign, design_id, current_user, "Design"))
    await db.commit()
    return Response(status_code=204)


@router.get("/vitamin-d/designs/{design_id}/report.pdf")
async def design_pdf(design_id: uuid.UUID, option: int = 0, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    d = _view(await get_owned(db, models.VitaminDDesign, design_id, current_user, "Design"))
    if not 0 <= option < len(d["options"]):
        raise BadRequestException("INVALID_OPTION", "Unknown recipe option.")
    pdf = await run_in_threadpool(generate_vitamin_d_pdf, d, d["options"][option])
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="NutriAI_VitaminD_{d["format"]}.pdf"'})
