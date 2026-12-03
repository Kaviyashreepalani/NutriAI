from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import client_ip
from app.core.errors import NotFoundException
from app.core.security import auth_rate_limiter
from app.db.session import check_database, get_db
from app.services.llm import client

router = APIRouter(tags=["public"])


class ContactRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    subject: str = Field(min_length=2, max_length=200)
    message: str = Field(min_length=10, max_length=4000)


@router.get("/health")
async def health():
    return {"status": "ok", "database": await check_database(), "ai_provider": client.provider_name()}


@router.get("/public/statistics")
async def statistics(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.Statistic, models.ReferenceCatalog)
                             .outerjoin(models.ReferenceCatalog, models.Statistic.reference_id == models.ReferenceCatalog.id)
                             .where(models.Statistic.status == "verified"))).all()
    return [{"id": str(s.id), "metric_name": s.metric_name, "value": float(s.value) if s.value is not None else None, "unit": s.unit,
             "population_group": s.population_group, "survey_name": s.survey_name, "survey_year": s.survey_year,
             "definition": s.definition, "citation": r.citation if r else None} for s, r in rows]


@router.get("/public/formats")
async def formats(db: AsyncSession = Depends(get_db)):
    cats = (await db.execute(select(models.ProductCategory).order_by(models.ProductCategory.slug))).scalars().all()
    return [{"slug": c.slug, "name": c.name, "description": c.description,
             "serving_size_g": (c.format_template or {}).get("serving_size_g"),
             "preparation": (c.format_template or {}).get("preparation_instructions"),
             "storage": (c.format_template or {}).get("storage_instructions")} for c in cats]


@router.post("/public/contact", status_code=201)
async def contact(payload: ContactRequest, request: Request, db: AsyncSession = Depends(get_db)):
    auth_rate_limiter.check(f"contact:{client_ip(request)}")
    db.add(models.ContactMessage(name=payload.name, email=payload.email, subject=payload.subject, message=payload.message))
    await db.commit()
    return {"success": True}


@router.get("/learn")
async def learn_list(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.EducationalContent).where(models.EducationalContent.status != "draft")
                             .order_by(models.EducationalContent.created_at))).scalars().all()
    return [{"slug": r.slug, "title": r.title, "category": r.category,
             "excerpt": {k: (v or "").split("\n\n")[0][:220] for k, v in (r.body or {}).items()}} for r in rows]


@router.get("/learn/{slug}")
async def learn_detail(slug: str, db: AsyncSession = Depends(get_db)):
    r = (await db.execute(select(models.EducationalContent).where(models.EducationalContent.slug == slug))).scalar_one_or_none()
    if not r:
        raise NotFoundException("Article", slug)
    return {"slug": r.slug, "title": r.title, "category": r.category, "body": r.body, "status": r.status,
            "translation_review_status": r.translation_review_status, "references": r.references_list}
