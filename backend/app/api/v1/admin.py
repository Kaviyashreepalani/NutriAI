"""Admin & nutritionist console. Nutritionists can read and curate ingredient data; only admins manage orders,
statistics and audit logs. No endpoint here exposes any user's health data."""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import log_audit_event, require_role
from app.api.serializers import iso, num
from app.core.errors import NotFoundException
from app.db.session import get_db

router = APIRouter(prefix="/admin", tags=["admin"])
staff = require_role(["admin", "nutritionist"])
admin_only = require_role(["admin"])


class IngredientUpdate(BaseModel):
    cost_per_kg_inr: Optional[float] = Field(default=None, gt=0, le=100000)
    availability: Optional[str] = Field(default=None, pattern="^(high|medium|seasonal|discontinued)$")
    max_inclusion_pct: Optional[float] = Field(default=None, gt=0, le=100)
    data_status: Optional[str] = Field(default=None, pattern="^(draft|verified)$")


class OrderStatusUpdate(BaseModel):
    status: str = Field(pattern="^(confirmed|processing|shipped|delivered|cancelled)$")
    note: Optional[str] = Field(default=None, max_length=300)


class StatisticUpdate(BaseModel):
    value: Optional[float] = None
    status: str = Field(pattern="^(verified|pending)$")


@router.get("/overview")
async def overview(user: models.User = Depends(staff), db: AsyncSession = Depends(get_db)):
    async def count(model, *where):
        return (await db.execute(select(func.count()).select_from(model).where(*where))).scalar_one()
    return {
        "users": await count(models.User, models.User.deleted_at.is_(None)),
        "reports": await count(models.UploadedReport, models.UploadedReport.deleted_at.is_(None)),
        "assessments": await count(models.NutritionalAssessment),
        "formulations": await count(models.ProductFormulation, models.ProductFormulation.is_catalog.is_(False)),
        "orders": await count(models.Order),
        "ingredients": await count(models.Ingredient),
        "ingredients_verified": await count(models.Ingredient, models.Ingredient.data_status == "verified"),
        "safety_blocked": await count(models.NutritionalAssessment, models.NutritionalAssessment.safety_status == "blocked"),
        "role": user.role,
    }


@router.get("/ingredients")
async def ingredients(_: models.User = Depends(staff), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.Ingredient).order_by(models.Ingredient.category, models.Ingredient.name))).scalars().all()
    return [{"id": str(i.id), "name": i.name, "category": i.category, "diet_class": i.diet_class, "allergens": list(i.allergens or []),
             "cost_per_kg_inr": num(i.cost_per_kg_inr), "availability": i.availability, "min_inclusion_pct": num(i.min_inclusion_pct),
             "max_inclusion_pct": num(i.max_inclusion_pct), "data_status": i.data_status, "source_db": i.source_db} for i in rows]


@router.patch("/ingredients/{ingredient_id}")
async def update_ingredient(ingredient_id: uuid.UUID, payload: IngredientUpdate, user: models.User = Depends(staff), db: AsyncSession = Depends(get_db)):
    ing = await db.get(models.Ingredient, ingredient_id)
    if not ing:
        raise NotFoundException("Ingredient", ingredient_id)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    for k, v in changes.items():
        setattr(ing, k, v)
    ing.version = (ing.version or 1) + 1
    await log_audit_event(db, user.id, "ingredient_update", "ingredients", str(ing.id), changes, commit=False)
    await db.commit()
    return {"id": str(ing.id), **changes}


@router.get("/orders")
async def orders(_: models.User = Depends(admin_only), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.Order).order_by(desc(models.Order.created_at)).limit(200))).scalars().all()
    return [{"id": str(o.id), "order_number": o.order_number, "status": o.status, "total": num(o.total), "created_at": iso(o.created_at),
             "city": (o.shipping_address or {}).get("city")} for o in rows]


@router.patch("/orders/{order_id}/status")
async def update_order(order_id: uuid.UUID, payload: OrderStatusUpdate, user: models.User = Depends(admin_only), db: AsyncSession = Depends(get_db)):
    o = await db.get(models.Order, order_id)
    if not o:
        raise NotFoundException("Order", order_id)
    o.status = payload.status
    db.add(models.OrderStatusEvent(order_id=o.id, status=payload.status, note=payload.note or "Updated by admin"))
    await log_audit_event(db, user.id, "order_status", "orders", str(o.id), {"status": payload.status}, commit=False)
    await db.commit()
    return {"id": str(o.id), "status": o.status}


@router.get("/statistics")
async def statistics(_: models.User = Depends(staff), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.Statistic).order_by(models.Statistic.metric_name))).scalars().all()
    return [{"id": str(s.id), "metric_name": s.metric_name, "value": num(s.value), "unit": s.unit, "population_group": s.population_group,
             "survey_name": s.survey_name, "survey_year": s.survey_year, "status": s.status} for s in rows]


@router.patch("/statistics/{stat_id}")
async def update_statistic(stat_id: uuid.UUID, payload: StatisticUpdate, user: models.User = Depends(admin_only), db: AsyncSession = Depends(get_db)):
    s = await db.get(models.Statistic, stat_id)
    if not s:
        raise NotFoundException("Statistic", stat_id)
    s.value, s.status = payload.value, payload.status
    await log_audit_event(db, user.id, "statistic_update", "statistics", str(s.id), payload.model_dump(), commit=False)
    await db.commit()
    return {"id": str(s.id), "value": payload.value, "status": payload.status}


@router.get("/audit-logs")
async def audit_logs(_: models.User = Depends(admin_only), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.AuditLog).order_by(desc(models.AuditLog.created_at)).limit(200))).scalars().all()
    return [{"id": str(r.id), "user_id": str(r.user_id) if r.user_id else None, "action": r.action, "resource_type": r.resource_type,
             "resource_id": r.resource_id, "details": r.details, "ip_address": r.ip_address, "at": iso(r.created_at)} for r in rows]
