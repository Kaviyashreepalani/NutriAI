import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user, get_owned
from app.api.serializers import iso
from app.db.session import get_db
from app.services.llm import client
from app.services.llm.assistant import answer

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: Optional[uuid.UUID] = None
    language: str = Field(default="en", pattern="^(en|ta|hi|te|ml)$")
    input_mode: str = Field(default="text", pattern="^(text|voice)$")


async def load_articles(db: AsyncSession) -> List[Dict[str, Any]]:
    from app.seed.data.education import EDUCATION_MODULES_SEED

    keywords = {m["slug"]: m.get("keywords", []) for m in EDUCATION_MODULES_SEED}
    rows = (await db.execute(select(models.EducationalContent).where(models.EducationalContent.status != "draft"))).scalars().all()
    return [{"slug": r.slug, "title": r.title, "body": r.body, "keywords": keywords.get(r.slug, [])} for r in rows]


async def _user_context(db: AsyncSession, user: models.User) -> Dict[str, Any]:
    ctx: Dict[str, Any] = {"age": user.age}
    a = (await db.execute(select(models.NutritionalAssessment).where(models.NutritionalAssessment.user_id == user.id)
                          .order_by(desc(models.NutritionalAssessment.created_at)).limit(1))).scalar_one_or_none()
    if a:
        meta = (a.nutrient_targets or {}).get("_meta", {})
        ctx["latest_assessment"] = {"safety_status": a.safety_status, "anaemia_severity": meta.get("anaemia_severity"),
                                    "patterns": meta.get("patterns"), "lab_values": meta.get("labs_used"),
                                    "findings": [f.get("detail") for f in (a.findings or [])][:6]}
    rec = (await db.execute(select(models.GeneratedRecommendation).where(models.GeneratedRecommendation.user_id == user.id)
                            .order_by(desc(models.GeneratedRecommendation.generated_at), models.GeneratedRecommendation.rank).limit(1))).scalar_one_or_none()
    if rec:
        f = await db.get(models.ProductFormulation, rec.formulation_id)
        totals = f.nutrient_results_per_serving or {}
        ctx["latest_product"] = {"name": (f.product_name or {}).get("en"), "serving_g": float(f.serving_size_g),
                                 "iron_mg": round(float(totals.get("iron", 0)), 1), "vitamin_c_mg": round(float(totals.get("vit_c", 0)), 1),
                                 "cost_per_serving_inr": float(f.cost_per_serving_inr),
                                 "absorbable_iron_mg": (f.bioavailability or {}).get("absorbable_iron_mg")}
    return ctx


def _msg(m: models.ChatMessage) -> Dict[str, Any]:
    return {"id": str(m.id), "role": m.role, "content": m.content, "created_at": iso(m.created_at),
            "sources": (m.grounding or {}).get("sources", []), "mode": (m.grounding or {}).get("mode")}


@router.post("/message")
async def send_message(payload: ChatRequest, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if payload.session_id:
        session = await get_owned(db, models.ChatSession, payload.session_id, current_user, "Chat session")
        session.language = payload.language
    else:
        session = models.ChatSession(user_id=current_user.id, scope="personalized", language=payload.language)
        db.add(session)
        await db.flush()
    history_rows = (await db.execute(select(models.ChatMessage).where(models.ChatMessage.session_id == session.id)
                                     .order_by(desc(models.ChatMessage.created_at)).limit(8))).scalars().all()
    history = [{"role": m.role, "content": m.content} for m in reversed(history_rows)]

    db.add(models.ChatMessage(session_id=session.id, role="user", content=payload.message, grounding={}, safety_flags={},
                              input_mode=payload.input_mode))
    result = await answer(payload.message, payload.language, await load_articles(db), await _user_context(db, current_user), history)
    reply = models.ChatMessage(session_id=session.id, role="assistant", content=result["content"],
                               grounding={"sources": result["sources"], "mode": result["mode"]},
                               safety_flags={"number_guard_passed": result["number_guard_passed"], "rejected": result.get("rejected", [])},
                               input_mode="text")
    db.add(reply)
    await db.commit()
    return {"session_id": str(session.id), "message": _msg(reply), "ai_enabled": client.is_available()}


@router.get("/session")
async def latest_session(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    session = (await db.execute(select(models.ChatSession).where(models.ChatSession.user_id == current_user.id)
                                .order_by(desc(models.ChatSession.updated_at)).limit(1))).scalar_one_or_none()
    if not session:
        return {"session_id": None, "messages": [], "ai_enabled": client.is_available()}
    msgs = (await db.execute(select(models.ChatMessage).where(models.ChatMessage.session_id == session.id)
                             .order_by(models.ChatMessage.created_at).limit(100))).scalars().all()
    return {"session_id": str(session.id), "messages": [_msg(m) for m in msgs], "ai_enabled": client.is_available()}
