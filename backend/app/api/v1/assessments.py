import uuid
from typing import Dict, Optional

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user, get_owned
from app.api.serializers import assessment as serialize_assessment
from app.core.config import settings
from app.core.errors import BadRequestException, NotFoundException
from app.db.session import get_db
from app.services.assessment.evaluator import evaluate
from app.services.assessment.reference import RULE_VERSION
from app.services.ocr.normalizer import PARAMETER_DEFINITIONS, is_value_plausible

router = APIRouter(prefix="/assessments", tags=["assessments"])

PREGNANCY = "^(not_pregnant|pregnant_trimester_1|pregnant_trimester_2|pregnant_trimester_3|lactating)$"


class AssessmentCreate(BaseModel):
    report_id: Optional[uuid.UUID] = None
    # Values typed by the user, in canonical units (Hb g/dL, ferritin ng/mL, MCV fL, B12 pg/mL, folate ng/mL, CRP mg/L ...)
    manual_labs: Dict[str, float] = Field(default_factory=dict)
    pregnancy_status: Optional[str] = Field(default=None, pattern=PREGNANCY)


async def _rule_set_id(db: AsyncSession) -> uuid.UUID:
    rs = (await db.execute(select(models.AssessmentRuleSet).where(models.AssessmentRuleSet.version == RULE_VERSION))).scalar_one_or_none()
    if rs is None:
        rs = models.AssessmentRuleSet(version=RULE_VERSION, rules={"engine": "app.services.assessment.evaluator", "version": RULE_VERSION}, status="draft")
        db.add(rs)
        await db.flush()
    return rs.id


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_assessment(payload: AssessmentCreate, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    labs: Dict[str, float] = {}
    if payload.report_id:
        report = await get_owned(db, models.UploadedReport, payload.report_id, current_user, "Report")
        if report.ocr_status != "confirmed":
            raise BadRequestException("REPORT_NOT_CONFIRMED", "Please review and confirm the report values first.")
        rows = (await db.execute(
            select(models.ExtractedLabResult, models.LabParameter.code)
            .join(models.LabParameter, models.ExtractedLabResult.parameter_id == models.LabParameter.id)
            .where(models.ExtractedLabResult.report_id == report.id)
        )).all()
        for r, code in rows:
            if r.canonical_value is not None:
                labs[code] = float(r.canonical_value)
    for code, value in (payload.manual_labs or {}).items():
        code = code.upper()
        if code not in PARAMETER_DEFINITIONS:
            raise BadRequestException("UNKNOWN_TEST", f"Unknown test '{code}'.")
        if not is_value_plausible(code, float(value)):
            meta = PARAMETER_DEFINITIONS[code]
            raise BadRequestException("IMPLAUSIBLE_VALUE", f"{code} value looks wrong. Please check it.",
                                      {"parameter": code, "min": meta["plausible_min"], "max": meta["plausible_max"], "unit": meta["canonical_unit"]})
        labs[code] = float(value)

    health = (await db.execute(select(models.HealthInformation).where(models.HealthInformation.user_id == current_user.id))).scalar_one_or_none()
    pregnancy = payload.pregnancy_status or (health.pregnancy_status if health else "not_pregnant")
    if payload.pregnancy_status:
        if health:
            health.pregnancy_status = payload.pregnancy_status
        else:
            db.add(models.HealthInformation(user_id=current_user.id, pregnancy_status=payload.pregnancy_status))

    result = evaluate(current_user.age, pregnancy, labs)
    targets = dict(result["nutrient_targets"])
    targets["_meta"] = {k: result[k] for k in ("pregnancy_status", "anaemia_severity", "hb_cutoff_group", "patterns", "labs_used")}
    a = models.NutritionalAssessment(
        user_id=current_user.id, report_id=payload.report_id, rule_set_id=await _rule_set_id(db),
        reference_set_version=result["rule_version"], age_years_at_assessment=result["age"],
        life_stage=result["life_stage"] or "out_of_scope", findings=result["findings"], nutrient_targets=targets,
        safety_status=result["safety_status"], safety_messages=[{"severity": f["severity"], "message_key": f["message_key"]} for f in result["findings"]],
    )
    db.add(a)
    await db.commit()
    return serialize_assessment(a, settings.ALLOW_GENERATION_WITH_REFERRAL)


@router.get("/latest")
async def latest_assessment(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    a = (await db.execute(select(models.NutritionalAssessment).where(models.NutritionalAssessment.user_id == current_user.id)
                          .order_by(desc(models.NutritionalAssessment.created_at)).limit(1))).scalar_one_or_none()
    if not a:
        raise NotFoundException("Assessment", "latest")
    return serialize_assessment(a, settings.ALLOW_GENERATION_WITH_REFERRAL)


@router.get("/{assessment_id}")
async def get_assessment(assessment_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    a = await get_owned(db, models.NutritionalAssessment, assessment_id, current_user, "Assessment")
    return serialize_assessment(a, settings.ALLOW_GENERATION_WITH_REFERRAL)
