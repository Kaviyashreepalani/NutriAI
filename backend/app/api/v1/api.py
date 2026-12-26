from fastapi import APIRouter

from app.api.v1.account import router as account_router
from app.api.v1.admin import router as admin_router
from app.api.v1.assessments import router as assessments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.commerce import router as commerce_router
from app.api.v1.formulations import router as formulations_router
from app.api.v1.profile import router as profile_router
from app.api.v1.progress import router as progress_router
from app.api.v1.public import router as public_router
from app.api.v1.reports import router as reports_router
from app.api.v1.vitamin_d import router as vitamin_d_router

api_router = APIRouter(prefix="/api/v1")

for r in (public_router, auth_router, profile_router, reports_router, assessments_router, formulations_router,
          progress_router, commerce_router, chat_router, account_router, admin_router, vitamin_d_router):
    api_router.include_router(r)
