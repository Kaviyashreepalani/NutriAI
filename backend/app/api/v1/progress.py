"""Adherence tracking. Only real data is shown: logged servings and Hb values from the user's own confirmed reports.
No efficacy claims: Hb changes are displayed as recorded, never attributed to the product."""
import uuid
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user, get_owned
from app.api.serializers import iso
from app.core.errors import BadRequestException, NotFoundException
from app.db.session import get_db

router = APIRouter(prefix="/progress", tags=["progress"])


class PlanCreate(BaseModel):
    recommendation_id: uuid.UUID
    total_servings: int = Field(default=28, ge=7, le=180)


class LogToggle(BaseModel):
    plan_id: Optional[uuid.UUID] = None
    logged_on: Optional[date] = None


class ReminderUpdate(BaseModel):
    reminder_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    is_enabled: bool = True


async def _active_plan(db: AsyncSession, user_id) -> Optional[models.ConsumptionPlan]:
    return (await db.execute(select(models.ConsumptionPlan).where(models.ConsumptionPlan.user_id == user_id,
            models.ConsumptionPlan.status == "active").order_by(desc(models.ConsumptionPlan.created_at)).limit(1))).scalar_one_or_none()


def _streak(days: set, today: date) -> int:
    d = today if today in days else today - timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= timedelta(days=1)
    return n


@router.post("/plans", status_code=status.HTTP_201_CREATED)
async def start_plan(payload: PlanCreate, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rec = await get_owned(db, models.GeneratedRecommendation, payload.recommendation_id, current_user, "Recommendation")
    current = await _active_plan(db, current_user.id)
    if current:
        current.status = "completed"
    plan = models.ConsumptionPlan(user_id=current_user.id, formulation_id=rec.formulation_id, total_servings=payload.total_servings,
                                  daily_target_servings=1, start_date=date.today(), status="active")
    db.add(plan)
    await db.commit()
    return await overview(current_user, db)


@router.post("/log")
async def toggle_log(payload: LogToggle, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    plan = (await get_owned(db, models.ConsumptionPlan, payload.plan_id, current_user, "Plan")) if payload.plan_id else await _active_plan(db, current_user.id)
    if not plan:
        raise BadRequestException("NO_ACTIVE_PLAN", "Start a plan from one of your recommendations first.")
    day = payload.logged_on or date.today()
    if day > date.today() or day < plan.start_date or day < date.today() - timedelta(days=7):
        raise BadRequestException("INVALID_DATE", "You can log today or up to 7 days back, within your plan.")
    existing = (await db.execute(select(models.ConsumptionLog).where(models.ConsumptionLog.plan_id == plan.id,
                                                                     models.ConsumptionLog.logged_on == day))).scalar_one_or_none()
    if existing:
        await db.delete(existing)
    else:
        db.add(models.ConsumptionLog(plan_id=plan.id, user_id=current_user.id, logged_on=day, servings_consumed=1))
    await db.commit()
    return await overview(current_user, db)


@router.get("")
async def overview(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    today = date.today()
    plan = await _active_plan(db, current_user.id)
    plan_view = None
    calendar = []
    if plan:
        f = await db.get(models.ProductFormulation, plan.formulation_id)
        logs = (await db.execute(select(models.ConsumptionLog).where(models.ConsumptionLog.plan_id == plan.id))).scalars().all()
        days = {lg.logged_on for lg in logs}
        elapsed = max(1, min((today - plan.start_date).days + 1, plan.total_servings))
        consumed = sum(lg.servings_consumed for lg in logs)
        plan_view = {
            "id": str(plan.id), "formulation_id": str(plan.formulation_id), "product_name": (f.product_name or {}) if f else {},
            "start_date": iso(plan.start_date), "total_servings": plan.total_servings, "servings_consumed": consumed,
            "days_elapsed": elapsed, "adherence_pct": round(min(len([d for d in days if d <= today]), elapsed) / elapsed * 100),
            "streak_days": _streak(days, today), "today_logged": today in days,
            "end_date": iso(plan.start_date + timedelta(days=plan.total_servings - 1)),
        }
        for i in range(27, -1, -1):
            d = today - timedelta(days=i)
            calendar.append({"date": iso(d), "logged": d in days, "in_plan": d >= plan.start_date})

    # Hb history: real values from confirmed reports only
    rows = (await db.execute(
        select(models.UploadedReport, models.ExtractedLabResult, models.LabParameter.code)
        .join(models.ExtractedLabResult, models.ExtractedLabResult.report_id == models.UploadedReport.id)
        .join(models.LabParameter, models.ExtractedLabResult.parameter_id == models.LabParameter.id)
        .where(models.UploadedReport.user_id == current_user.id, models.UploadedReport.deleted_at.is_(None),
               models.UploadedReport.ocr_status == "confirmed", models.LabParameter.code.in_(["HB", "FERRITIN"]))
    )).all()
    by_report: dict = {}
    for r, res, code in rows:
        key = str(r.id)
        entry = by_report.setdefault(key, {"report_id": key, "date": iso(r.report_date or r.created_at.date())})
        entry[code.lower()] = float(res.canonical_value) if res.canonical_value is not None else None
    lab_trend = sorted(by_report.values(), key=lambda e: e["date"])

    reminder = (await db.execute(select(models.Reminder).where(models.Reminder.user_id == current_user.id))).scalar_one_or_none()
    return {"plan": plan_view, "calendar": calendar, "lab_trend": lab_trend,
            "reminder": {"reminder_time": reminder.reminder_time, "is_enabled": reminder.is_enabled} if reminder else None}


@router.put("/reminder")
async def set_reminder(payload: ReminderUpdate, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    r = (await db.execute(select(models.Reminder).where(models.Reminder.user_id == current_user.id))).scalar_one_or_none()
    if r:
        r.reminder_time, r.is_enabled = payload.reminder_time, payload.is_enabled
    else:
        db.add(models.Reminder(user_id=current_user.id, reminder_time=payload.reminder_time, is_enabled=payload.is_enabled))
    await db.commit()
    return {"reminder_time": payload.reminder_time, "is_enabled": payload.is_enabled}


@router.post("/plans/{plan_id}/stop")
async def stop_plan(plan_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    plan = await get_owned(db, models.ConsumptionPlan, plan_id, current_user, "Plan")
    if plan.status != "active":
        raise NotFoundException("Active plan", plan_id)
    plan.status = "completed"
    await db.commit()
    return await overview(current_user, db)
