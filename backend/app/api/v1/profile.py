from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user
from app.api.serializers import iso, num, user_session
from app.core.errors import BadRequestException
from app.db.session import get_db
from app.services.formulation.candidates import CANONICAL_ALLERGENS, normalize_allergens

router = APIRouter(prefix="/profile", tags=["profile"])

DIETS = ("vegetarian", "vegan", "eggetarian", "jain", "non_vegetarian")
PREGNANCY = ("not_pregnant", "pregnant_trimester_1", "pregnant_trimester_2", "pregnant_trimester_3", "lactating")


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=32)
    city: Optional[str] = Field(default=None, max_length=128)
    state: Optional[str] = Field(default=None, max_length=128)
    pin_code: Optional[str] = Field(default=None, pattern=r"^([1-9][0-9]{5})?$")
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|ta|hi|te|ml)$")
    diet_type: Optional[str] = Field(default=None, pattern="^(" + "|".join(DIETS) + ")$")
    allergens: Optional[List[str]] = None
    disliked_foods: Optional[List[str]] = Field(default=None, max_length=20)
    budget_per_serving_inr: Optional[float] = Field(default=None, ge=5, le=200)
    pregnancy_status: Optional[str] = Field(default=None, pattern="^(" + "|".join(PREGNANCY) + ")$")


class MeasurementCreate(BaseModel):
    height_cm: float = Field(ge=80, le=230)
    weight_kg: float = Field(ge=15, le=200)
    measured_on: Optional[date] = None


async def load_preferences(db: AsyncSession, user_id) -> Dict[str, Any]:
    diet = (await db.execute(select(models.DietaryPreference).where(models.DietaryPreference.user_id == user_id)
                             .order_by(desc(models.DietaryPreference.effective_from)).limit(1))).scalar_one_or_none()
    allergies = (await db.execute(select(models.Allergy).where(models.Allergy.user_id == user_id, models.Allergy.is_active.is_(True)))).scalars().all()
    health = (await db.execute(select(models.HealthInformation).where(models.HealthInformation.user_id == user_id))).scalar_one_or_none()
    return {
        "diet_type": diet.diet_type if diet else "vegetarian",
        "disliked_foods": list(diet.disliked_foods or []) if diet else [],
        "budget_per_serving_inr": num(diet.budget_per_serving_inr) if diet else 30.0,
        "allergens": sorted({a.allergen_code for a in allergies}),
        "pregnancy_status": health.pregnancy_status if health else "not_pregnant",
    }


def _completion(profile: models.UserProfile, prefs: Dict[str, Any], has_measurement: bool) -> int:
    checks = [bool(profile.full_name), bool(profile.city), bool(profile.state), bool(prefs.get("diet_type")),
              prefs.get("pregnancy_status") is not None, has_measurement, bool(profile.phone)]
    return int(round(sum(checks) / len(checks) * 100))


async def _full(db: AsyncSession, user: models.User) -> Dict[str, Any]:
    profile = (await db.execute(select(models.UserProfile).where(models.UserProfile.user_id == user.id))).scalar_one()
    prefs = await load_preferences(db, user.id)
    m = (await db.execute(select(models.PhysicalMeasurement).where(models.PhysicalMeasurement.user_id == user.id)
                          .order_by(desc(models.PhysicalMeasurement.measured_on)).limit(1))).scalar_one_or_none()
    return {
        "user": user_session(user, profile),
        "profile": {"full_name": profile.full_name, "phone": profile.phone, "city": profile.city, "state": profile.state,
                    "pin_code": profile.pin_code, "address_line": profile.address_line},
        "preferences": prefs,
        "latest_measurement": {"height_cm": num(m.height_cm, 1), "weight_kg": num(m.weight_kg, 1), "bmi": num(m.bmi, 1),
                               "measured_on": iso(m.measured_on)} if m else None,
        "options": {"diets": DIETS, "allergens": CANONICAL_ALLERGENS, "pregnancy_status": PREGNANCY},
    }


@router.get("")
async def get_profile(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _full(db, current_user)


@router.patch("")
async def update_profile(payload: ProfileUpdate, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    data = payload.model_dump(exclude_unset=True)
    profile = (await db.execute(select(models.UserProfile).where(models.UserProfile.user_id == current_user.id))).scalar_one()
    for k in ("full_name", "phone", "city", "state", "pin_code"):
        if k in data:
            setattr(profile, k, (data[k] or None) if k != "full_name" else data[k].strip())
    if data.get("preferred_language"):
        current_user.preferred_language = data["preferred_language"]

    if any(k in data for k in ("diet_type", "disliked_foods", "budget_per_serving_inr")):
        current = await load_preferences(db, current_user.id)
        db.add(models.DietaryPreference(
            user_id=current_user.id,
            diet_type=data.get("diet_type") or current["diet_type"],
            disliked_foods=[d.strip()[:64] for d in (data.get("disliked_foods") if "disliked_foods" in data else current["disliked_foods"]) or [] if d.strip()],
            budget_per_serving_inr=data.get("budget_per_serving_inr") or current["budget_per_serving_inr"],
        ))
    if "allergens" in data and data["allergens"] is not None:
        wanted = set(normalize_allergens(data["allergens"]))
        existing = (await db.execute(select(models.Allergy).where(models.Allergy.user_id == current_user.id))).scalars().all()
        for a in existing:
            a.is_active = a.allergen_code in wanted
            wanted.discard(a.allergen_code)
        for code in wanted:
            db.add(models.Allergy(user_id=current_user.id, allergen_code=code, kind="allergy"))
    if data.get("pregnancy_status"):
        health = (await db.execute(select(models.HealthInformation).where(models.HealthInformation.user_id == current_user.id))).scalar_one_or_none()
        if health:
            health.pregnancy_status = data["pregnancy_status"]
        else:
            db.add(models.HealthInformation(user_id=current_user.id, pregnancy_status=data["pregnancy_status"]))
    await db.flush()
    prefs = await load_preferences(db, current_user.id)
    has_m = (await db.execute(select(models.PhysicalMeasurement.id).where(models.PhysicalMeasurement.user_id == current_user.id).limit(1))).first() is not None
    profile.profile_completion_pct = _completion(profile, prefs, has_m)
    await db.commit()
    return await _full(db, current_user)


@router.get("/measurements")
async def list_measurements(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(models.PhysicalMeasurement).where(models.PhysicalMeasurement.user_id == current_user.id)
                             .order_by(desc(models.PhysicalMeasurement.measured_on)))).scalars().all()
    return [{"id": str(m.id), "height_cm": num(m.height_cm, 1), "weight_kg": num(m.weight_kg, 1), "bmi": num(m.bmi, 1),
             "measured_on": iso(m.measured_on)} for m in rows]


@router.post("/measurements", status_code=201)
async def add_measurement(payload: MeasurementCreate, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    bmi = payload.weight_kg / ((payload.height_cm / 100) ** 2)
    if not 8 <= bmi <= 80:
        raise BadRequestException("MEASUREMENT_IMPLAUSIBLE", "This height and weight don't fit together. Please check both.")
    if payload.measured_on and not date.today() - timedelta(days=3650) <= payload.measured_on <= date.today():
        raise BadRequestException("INVALID_DATE", "Please choose a date in the last ten years.")
    m = models.PhysicalMeasurement(user_id=current_user.id, measured_on=payload.measured_on or date.today(),
                                   height_cm=payload.height_cm, weight_kg=payload.weight_kg, bmi=round(bmi, 2))
    db.add(m)
    await db.commit()
    return {"id": str(m.id), "height_cm": payload.height_cm, "weight_kg": payload.weight_kg, "bmi": round(bmi, 1), "measured_on": iso(m.measured_on)}
