from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import client_ip, get_current_user, log_audit_event
from app.api.serializers import user_session
from app.core.config import settings
from app.core.errors import BadRequestException, ConflictException, UnauthorizedException
from app.core.security import auth_rate_limiter, create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.services.assessment.evaluator import age_on

router = APIRouter(prefix="/auth", tags=["auth"])
_DUMMY_HASH = hash_password("not-a-real-password")

DEMO_ACCOUNTS = [
    {"email": "ananya.demo@nutriai.app", "label": "demo.adolescent"},
    {"email": "kavita.demo@nutriai.app", "label": "demo.woman"},
    {"email": "sunita.demo@nutriai.app", "label": "demo.woman_older"},
    {"email": "admin@nutriai.app", "label": "demo.admin"},
]


class GuardianInfo(BaseModel):
    guardian_name: str = Field(min_length=2, max_length=255)
    guardian_relation: str = Field(min_length=2, max_length=64)
    guardian_contact: str = Field(min_length=6, max_length=64)
    consent: bool


def _strong_password(v: str) -> str:
    if not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
        raise ValueError("Password must contain letters and numbers.")
    return v


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    date_of_birth: date
    preferred_language: str = Field(default="en", pattern="^(en|ta|hi|te|ml)$")
    consent_data: bool
    consent_health: bool
    guardian: Optional[GuardianInfo] = None

    @field_validator("password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        return _strong_password(v)

    @field_validator("date_of_birth")
    @classmethod
    def sane_dob(cls, v: date) -> date:
        if v >= date.today() or v.year < 1900:
            raise ValueError("Enter a valid date of birth.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        return _strong_password(v)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class GuardianConsentRequest(GuardianInfo):
    pass


async def _profile(db: AsyncSession, user_id) -> Optional[models.UserProfile]:
    return (await db.execute(select(models.UserProfile).where(models.UserProfile.user_id == user_id))).scalar_one_or_none()


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    auth_rate_limiter.check(f"register:{client_ip(request)}")
    if not (payload.consent_data and payload.consent_health):
        raise BadRequestException("CONSENT_REQUIRED", "Consent to data and health-data processing is required to use NutriAI.")
    age = age_on(payload.date_of_birth)
    if age < 10:
        raise BadRequestException("AGE_OUT_OF_SCOPE", "NutriAI is designed for girls and women aged 10 and above.")
    if age < 18 and (payload.guardian is None or not payload.guardian.consent):
        raise BadRequestException("GUARDIAN_CONSENT_REQUIRED", "Users under 18 need a parent or guardian's consent.")

    email = payload.email.lower().strip()
    exists = (await db.execute(select(models.User.id).where(models.User.email == email))).scalar_one_or_none()
    if exists:
        raise ConflictException("An account with this email already exists. Please sign in.")

    user = models.User(
        auth_uid=f"local:{email}",
        auth_provider="local",
        email=email,
        password_hash=hash_password(payload.password),
        email_verified=False,
        role="user",  # roles are never self-assigned
        preferred_language=payload.preferred_language,
        date_of_birth=payload.date_of_birth,
        status="active",
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    await db.flush()
    db.add(models.UserProfile(user_id=user.id, full_name=payload.full_name.strip(), sex="female", profile_completion_pct=40))
    for purpose in ("data_processing", "health_data"):
        db.add(models.Consent(user_id=user.id, subject_type="self", purpose=purpose, granted=True, policy_version="v1.0"))
    if age < 18 and payload.guardian:
        g = models.Consent(user_id=user.id, subject_type="guardian", guardian_name=payload.guardian.guardian_name,
                           guardian_relation=payload.guardian.guardian_relation, guardian_contact=payload.guardian.guardian_contact,
                           purpose="data_processing", granted=True, policy_version="v1.0")
        db.add(g)
        await db.flush()
        user.guardian_consent_id = g.id
    db.add(models.Cart(user_id=user.id))
    await log_audit_event(db, user.id, "register", "users", str(user.id), ip_address=client_ip(request), commit=False)
    await db.commit()
    profile = await _profile(db, user.id)
    return {"token": create_access_token(user.id, user.role), "user": user_session(user, profile)}


@router.post("/login")
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = client_ip(request)
    auth_rate_limiter.check(f"login:{ip}")
    email = payload.email.lower().strip()
    user = (await db.execute(select(models.User).where(models.User.email == email))).scalar_one_or_none()
    # Always do the slow hash check, so response time does not reveal which emails have accounts.
    password_ok = verify_password(payload.password, user.password_hash if user and user.password_hash else _DUMMY_HASH)
    if not user or user.deleted_at is not None or not password_ok:
        raise UnauthorizedException("Incorrect email or password.")
    if user.status != "active":
        raise UnauthorizedException("This account is inactive.")
    user.last_login_at = datetime.now(timezone.utc)
    await log_audit_event(db, user.id, "login", "users", str(user.id), ip_address=ip, commit=False)
    await db.commit()
    profile = await _profile(db, user.id)
    return {"token": create_access_token(user.id, user.role), "user": user_session(user, profile)}


@router.get("/me")
async def me(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return user_session(current_user, await _profile(db, current_user.id))


@router.post("/change-password")
async def change_password(payload: ChangePasswordRequest, request: Request, current_user: models.User = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    """Changes the password, ends every other session, and returns a fresh token for this one."""
    auth_rate_limiter.check(f"password:{current_user.id}")
    if settings.ENABLE_DEMO_ACCOUNTS and current_user.email in {a["email"] for a in DEMO_ACCOUNTS}:
        raise BadRequestException("DEMO_ACCOUNT", "The password of a shared demo account cannot be changed.")
    if not verify_password(payload.current_password, current_user.password_hash):
        raise BadRequestException("WRONG_PASSWORD", "Your current password is not correct.")
    if payload.new_password == payload.current_password:
        raise BadRequestException("SAME_PASSWORD", "Choose a password you are not using now.")
    current_user.password_hash = hash_password(payload.new_password)
    current_user.password_changed_at = datetime.now(timezone.utc)
    await log_audit_event(db, current_user.id, "password_change", "users", str(current_user.id), ip_address=client_ip(request), commit=False)
    await db.commit()
    return {"token": create_access_token(current_user.id, current_user.role)}


@router.get("/demo-accounts")
async def demo_accounts():
    """Lists the seeded demo personas (only when ENABLE_DEMO_ACCOUNTS is on)."""
    if not settings.ENABLE_DEMO_ACCOUNTS or settings.APP_ENV == "production":
        return {"enabled": False, "accounts": []}
    return {"enabled": True, "password": settings.DEMO_PASSWORD, "accounts": DEMO_ACCOUNTS}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, request: Request):
    auth_rate_limiter.check(f"forgot:{client_ip(request)}")
    # The prototype has no email service; say so honestly instead of pretending to send a link.
    return {"success": False, "code": "EMAIL_NOT_CONFIGURED",
            "message": "Password reset by email is not available in this prototype. Please contact the project team."}


@router.post("/guardian-consent")
async def guardian_consent(payload: GuardianConsentRequest, current_user: models.User = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    if not payload.consent:
        raise BadRequestException("CONSENT_REQUIRED", "Guardian consent must be given.")
    g = models.Consent(user_id=current_user.id, subject_type="guardian", guardian_name=payload.guardian_name,
                       guardian_relation=payload.guardian_relation, guardian_contact=payload.guardian_contact,
                       purpose="data_processing", granted=True, policy_version="v1.0")
    db.add(g)
    await db.flush()
    current_user.guardian_consent_id = g.id
    await db.commit()
    return user_session(current_user, await _profile(db, current_user.id))
