"""Dashboard summary, data export, consent management and real account deletion."""
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user
from app.api.serializers import assessment as serialize_assessment
from app.api.serializers import formulation_card, iso, user_session
from app.api.v1.progress import overview as progress_overview
from app.core.config import settings
from app.db.session import get_db
from app.services.storage import get_storage_provider

router = APIRouter(tags=["account"])


class ConsentUpdate(BaseModel):
    purpose: str = Field(pattern="^(report_ocr|chatbot)$")
    granted: bool


@router.get("/dashboard")
async def dashboard(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    profile = (await db.execute(select(models.UserProfile).where(models.UserProfile.user_id == current_user.id))).scalar_one_or_none()
    a = (await db.execute(select(models.NutritionalAssessment).where(models.NutritionalAssessment.user_id == current_user.id)
                          .order_by(desc(models.NutritionalAssessment.created_at)).limit(1))).scalar_one_or_none()
    rec_row = (await db.execute(
        select(models.GeneratedRecommendation, models.ProductFormulation, models.ProductCategory)
        .join(models.ProductFormulation, models.GeneratedRecommendation.formulation_id == models.ProductFormulation.id)
        .join(models.ProductCategory, models.ProductFormulation.category_id == models.ProductCategory.id)
        .where(models.GeneratedRecommendation.user_id == current_user.id)
        .order_by(desc(models.GeneratedRecommendation.generated_at), models.GeneratedRecommendation.rank).limit(1)
    )).first()
    counts = {
        "reports": (await db.execute(select(func.count()).select_from(models.UploadedReport).where(
            models.UploadedReport.user_id == current_user.id, models.UploadedReport.deleted_at.is_(None)))).scalar_one(),
        "recommendations": (await db.execute(select(func.count()).select_from(models.GeneratedRecommendation).where(
            models.GeneratedRecommendation.user_id == current_user.id))).scalar_one(),
        "orders": (await db.execute(select(func.count()).select_from(models.Order).where(models.Order.user_id == current_user.id))).scalar_one(),
    }
    activity = []
    for r in (await db.execute(select(models.AuditLog).where(models.AuditLog.user_id == current_user.id,
              models.AuditLog.action.in_(["report_upload", "formulation_generated", "vitamin_d_design", "order_placed", "register"]))
              .order_by(desc(models.AuditLog.created_at)).limit(6))).scalars().all():
        activity.append({"action": r.action, "at": iso(r.created_at), "details": r.details or {}})
    progress = await progress_overview(current_user, db)
    return {
        "user": user_session(current_user, profile),
        "latest_assessment": serialize_assessment(a, settings.ALLOW_GENERATION_WITH_REFERRAL) if a else None,
        "latest_recommendation": ({"id": str(rec_row[0].id), "formulation": formulation_card(rec_row[1], rec_row[2])} if rec_row else None),
        "progress": progress,
        "counts": counts,
        "activity": activity,
    }


@router.get("/settings/export")
async def export_data(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Everything NutriAI stores about the user, as JSON (right of access)."""
    def rows(model, *where):
        return select(model).where(*where)

    out = {"exported_at": datetime.now(timezone.utc).isoformat(), "user": user_session(current_user, None)}
    for key, model in (("profile", models.UserProfile), ("consents", models.Consent), ("dietary_preferences", models.DietaryPreference),
                       ("allergies", models.Allergy), ("measurements", models.PhysicalMeasurement), ("reports", models.UploadedReport),
                       ("lab_results", models.ExtractedLabResult), ("assessments", models.NutritionalAssessment),
                       ("recommendations", models.GeneratedRecommendation), ("orders", models.Order), ("consumption_logs", models.ConsumptionLog),
                       ("vitamin_d_designs", models.VitaminDDesign)):
        items = (await db.execute(rows(model, model.user_id == current_user.id))).scalars().all()
        out[key] = [{c.name: getattr(i, c.name) for c in i.__table__.columns if not c.name.endswith("_encrypted") and c.name != "password_hash"} for i in items]
    body = json.dumps(out, default=str, ensure_ascii=False, indent=2)
    return Response(content=body, media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="nutriai-my-data.json"'})


@router.get("/settings/consents")
async def list_consents(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    items = (await db.execute(select(models.Consent).where(models.Consent.user_id == current_user.id).order_by(models.Consent.granted_at))).scalars().all()
    latest = {}
    for c in items:
        latest[c.purpose] = c.granted and c.revoked_at is None
    return {p: latest.get(p, p in ("report_ocr", "chatbot")) for p in ("data_processing", "health_data", "report_ocr", "chatbot")}


@router.patch("/settings/consent")
async def update_consent(payload: ConsentUpdate, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    db.add(models.Consent(user_id=current_user.id, subject_type="self", purpose=payload.purpose, granted=payload.granted, policy_version="v1.0",
                          revoked_at=None if payload.granted else datetime.now(timezone.utc)))
    await db.commit()
    return await list_consents(current_user, db)


@router.delete("/settings/account", status_code=204)
async def delete_account(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Permanently deletes the user's personal and health data (cascade) and uploaded files.
    Demo orders are deleted too. The audit log keeps only an anonymous 'account_deleted' event."""
    reports = (await db.execute(select(models.UploadedReport).where(models.UploadedReport.user_id == current_user.id))).scalars().all()
    storage = get_storage_provider()
    for r in reports:
        try:
            await storage.delete(r.storage_key)
        except Exception:
            pass
    uid = current_user.id
    db.add(models.AuditLog(user_id=None, action="account_deleted", resource_type="users", resource_id=None, details={}))
    # Children that reference user-owned formulations must go first (RESTRICT FKs).
    await db.execute(delete(models.ConsumptionPlan).where(models.ConsumptionPlan.user_id == uid))
    order_ids = select(models.Order.id).where(models.Order.user_id == uid)
    await db.execute(delete(models.OrderStatusEvent).where(models.OrderStatusEvent.order_id.in_(order_ids)))
    await db.execute(delete(models.OrderItem).where(models.OrderItem.order_id.in_(order_ids)))
    await db.execute(delete(models.Order).where(models.Order.user_id == uid))
    await db.execute(delete(models.AuditLog).where(models.AuditLog.user_id == uid))
    await db.execute(delete(models.User).where(models.User.id == uid))
    await db.commit()
    return Response(status_code=204)

