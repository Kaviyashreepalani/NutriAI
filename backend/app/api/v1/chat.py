import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user, get_owned, has_consent
from app.api.serializers import iso
from app.api.v1.profile import load_preferences
from app.api.v1.progress import overview as progress_overview
from app.core.config import settings
from app.core.errors import BadRequestException
from app.core.security import RateLimiter
from app.db.session import get_db
from app.services.assessment import reference as ref
from app.services.formulation.repository import load_ingredients
from app.services.llm import client, skills
from app.services.llm.assistant import answer
from app.services.llm.voice import MAX_BYTES, transcribe
from app.services.ocr.normalizer import PARAMETER_DEFINITIONS

voice_limiter = RateLimiter(20)
chat_limiter = RateLimiter(settings.CHAT_RATE_LIMIT_PER_MINUTE)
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


async def _about(db: AsyncSession, user: models.User, personal: bool) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """(context for the AI, material for cards). Without permission, only diet and allergies are used, to keep food suggestions safe."""
    prefs = await load_preferences(db, user.id)
    me: Dict[str, Any] = {"diet_type": prefs["diet_type"], "allergens": prefs["allergens"], "pregnancy_status": prefs["pregnancy_status"],
                          "life_stage": ref.life_stage_for(user.age, prefs["pregnancy_status"])}
    ctx: Dict[str, Any] = {"diet_type": prefs["diet_type"], "allergens": prefs["allergens"]}
    if not personal:
        me.update(pregnancy_status="not_pregnant", life_stage=ref.life_stage_for(user.age, "not_pregnant"))
        return ctx, me
    ctx["age"] = user.age
    if me["life_stage"]:
        ctx["daily_needs_icmr"] = ref.rda_for(me["life_stage"], prefs["pregnancy_status"])

    a = (await db.execute(select(models.NutritionalAssessment).where(models.NutritionalAssessment.user_id == user.id)
                          .order_by(desc(models.NutritionalAssessment.created_at)).limit(1))).scalar_one_or_none()
    if a:
        meta = (a.nutrient_targets or {}).get("_meta", {})
        labs = {k: v for k, v in (meta.get("labs_used") or {}).items() if v is not None}
        ctx["latest_assessment"] = {"safety_status": a.safety_status, "anaemia_severity": meta.get("anaemia_severity"),
                                    "patterns": meta.get("patterns"), "lab_values": labs,
                                    "cutoffs": {"haemoglobin_anaemia_below": ref.hb_cutoff_group(user.age, prefs["pregnancy_status"])[1],
                                                "ferritin_low_iron_stores_below": ref.FERRITIN_DEPLETED, "vitamin_d_deficient_below": ref.VITD_DEFICIENT,
                                                "vitamin_d_enough_from": ref.VITD_SUFFICIENT},
                                    "findings": [f.get("detail") for f in (a.findings or [])][:6]}
        me["results"] = {"type": "results", "date": iso(a.created_at), "severity": meta.get("anaemia_severity") or "unknown",
                         "safety_status": a.safety_status,
                         "labs": [{"code": k, "value": v, "unit": PARAMETER_DEFINITIONS.get(k, {}).get("canonical_unit")} for k, v in labs.items()]}
    row = (await db.execute(select(models.GeneratedRecommendation, models.ProductFormulation)
                            .join(models.ProductFormulation, models.GeneratedRecommendation.formulation_id == models.ProductFormulation.id)
                            .where(models.GeneratedRecommendation.user_id == user.id)
                            .order_by(desc(models.GeneratedRecommendation.generated_at), models.GeneratedRecommendation.rank).limit(1))).first()
    if row:
        rec, f = row
        parts = (await db.execute(select(models.FormulationIngredient, models.Ingredient)
                                  .join(models.Ingredient, models.FormulationIngredient.ingredient_id == models.Ingredient.id)
                                  .where(models.FormulationIngredient.formulation_id == f.id))).all()
        totals = f.nutrient_results_per_serving or {}
        me["recipe"] = {"type": "recipe", "id": str(rec.id), "name": f.product_name or {}, "serving_g": float(f.serving_size_g),
                        "cost_per_serving_inr": float(f.cost_per_serving_inr), "iron_mg": round(float(totals.get("iron", 0)), 1),
                        "vit_c_mg": round(float(totals.get("vit_c", 0)), 1), "absorbable_iron_mg": (f.bioavailability or {}).get("absorbable_iron_mg"),
                        "ingredients": [{"name": i.name, "local_names": i.local_names or {}, "category": i.category,
                                         "grams_per_serving": float(fi.grams_per_serving)} for fi, i in parts]}
        ctx["latest_recipe"] = {**{k: v for k, v in me["recipe"].items() if k not in ("type", "id", "name", "ingredients")},
                                "name": (f.product_name or {}).get("en"), "ingredients_g": {i.name: float(fi.grams_per_serving) for fi, i in parts}}
    progress = await progress_overview(user, db)
    if progress["plan"]:
        me["progress"] = {"type": "progress", **{k: progress["plan"][k] for k in ("product_name", "streak_days", "adherence_pct", "today_logged",
                                                                                "servings_consumed", "total_servings")}}
        ctx["progress"] = {k: v for k, v in me["progress"].items() if k not in ("type", "product_name")}
    if len(progress["lab_trend"]) > 1:
        ctx["haemoglobin_history"] = [{"date": e["date"], "hb": e.get("hb")} for e in progress["lab_trend"]][-5:]
    return ctx, me


def _msg(m: models.ChatMessage) -> Dict[str, Any]:
    g = m.grounding or {}
    return {"id": str(m.id), "role": m.role, "content": m.content, "created_at": iso(m.created_at), "sources": g.get("sources", []),
            "mode": g.get("mode"), "cards": g.get("cards", []), "actions": g.get("actions", []), "follow_ups": g.get("follow_ups", [])}


def _clean(text: str) -> str:
    return text.replace("\x00", "").strip()


@router.post("/message")
async def send_message(payload: ChatRequest, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    chat_limiter.check(str(current_user.id))
    message = _clean(payload.message)
    if not message:
        raise BadRequestException("EMPTY_MESSAGE", "Please type a question.")
    history: List[Dict[str, str]] = []
    if payload.session_id:
        session = await get_owned(db, models.ChatSession, payload.session_id, current_user, "Chat session")
        rows = (await db.execute(select(models.ChatMessage).where(models.ChatMessage.session_id == session.id)
                                 .order_by(desc(models.ChatMessage.created_at)).limit(8))).scalars().all()
        history = [{"role": m.role, "content": m.content} for m in reversed(rows)]
    else:
        session = models.ChatSession(id=uuid.uuid4(), user_id=current_user.id, scope="personalized")
        db.add(session)
    session.language = payload.language

    asked_at = datetime.now(timezone.utc)
    personal = await has_consent(db, current_user.id, "chatbot")  # Settings: "Let the assistant use my results"
    context, me = await _about(db, current_user, personal)
    skill = skills.plan(message, await load_ingredients(db), me, personal)
    result = await answer(message, payload.language, await load_articles(db), context, history, skill)

    db.add(models.ChatMessage(session_id=session.id, role="user", content=message, grounding={}, safety_flags={}, input_mode=payload.input_mode,
                              created_at=asked_at))
    session.updated_at = datetime.now(timezone.utc)
    reply = models.ChatMessage(session_id=session.id, role="assistant", content=result["content"], created_at=session.updated_at,
                               grounding={k: result[k] for k in ("sources", "mode", "cards", "actions", "follow_ups")},
                               safety_flags={"number_guard_passed": result["number_guard_passed"], "rejected": result.get("rejected", [])},
                               input_mode="text")
    db.add(reply)
    await db.commit()
    return {"session_id": str(session.id), "message": _msg(reply), "ai_enabled": client.is_available()}


@router.post("/transcribe")
async def transcribe_voice(file: UploadFile = File(...), language: str = Form(default="en", pattern="^(en|ta|hi|te|ml)$"),
                           current_user: models.User = Depends(get_current_user)):
    voice_limiter.check(str(current_user.id))
    return {"text": await transcribe(await file.read(MAX_BYTES + 1), language)}


async def _view(db: AsyncSession, session: Optional[models.ChatSession]) -> Dict[str, Any]:
    status = {"ai_enabled": client.is_available(), "voice_enabled": client.provider_name() == "gemini"}
    if not session:
        return {"session_id": None, "messages": [], **status}
    msgs = (await db.execute(select(models.ChatMessage).where(models.ChatMessage.session_id == session.id)
                             .order_by(desc(models.ChatMessage.created_at)).limit(100))).scalars().all()
    return {"session_id": str(session.id), "messages": [_msg(m) for m in reversed(msgs)], **status}


@router.get("/sessions")
async def list_sessions(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    first = (select(models.ChatMessage.content).where(models.ChatMessage.session_id == models.ChatSession.id, models.ChatMessage.role == "user")
             .order_by(models.ChatMessage.created_at).limit(1).correlate(models.ChatSession).scalar_subquery())
    rows = (await db.execute(select(models.ChatSession, first).where(models.ChatSession.user_id == current_user.id)
                             .order_by(desc(models.ChatSession.updated_at)).limit(30))).all()
    return [{"id": str(s.id), "title": (title or "")[:80], "updated_at": iso(s.updated_at)} for s, title in rows if title]


@router.get("/sessions/{session_id}")
async def get_session(session_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _view(db, await get_owned(db, models.ChatSession, session_id, current_user, "Chat session"))


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(session_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    session = await get_owned(db, models.ChatSession, session_id, current_user, "Chat session")
    await db.execute(delete(models.ChatMessage).where(models.ChatMessage.session_id == session.id))
    await db.execute(delete(models.ChatSession).where(models.ChatSession.id == session.id))
    await db.commit()


@router.get("/session")
async def latest_session(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _view(db, (await db.execute(select(models.ChatSession).where(models.ChatSession.user_id == current_user.id)
                                             .order_by(desc(models.ChatSession.updated_at)).limit(1))).scalar_one_or_none())
