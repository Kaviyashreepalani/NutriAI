import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import app.db.models  # noqa: F401  (register models)
from app.api.v1.api import api_router
from app.core.config import settings
from app.core.errors import AppException, format_error_response
from app.db.session import check_database
from app.services.llm import client as llm_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("nutriai")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.validate_runtime_configuration()
    if await check_database():
        log.info("Database connection OK.")
    else:
        log.error("Cannot reach the database at DATABASE_URL. Check backend/.env.")
    log.info("AI provider: %s", llm_client.provider_name())
    yield


app = FastAPI(
    title="NutriAI API",
    description="Personalised, ICMR-aligned food formulation for anaemia prevention. Deterministic code computes every number; the LLM only explains.",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.parsed_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(AppException)
async def app_exception(_: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content=format_error_response(exc.code, exc.message, exc.details))


@app.exception_handler(StarletteHTTPException)
async def http_exception(_: Request, exc: StarletteHTTPException):
    code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(exc.status_code, "HTTP_ERROR")
    return JSONResponse(status_code=exc.status_code, content=format_error_response(code, str(exc.detail)))


@app.exception_handler(RequestValidationError)
async def validation_exception(_: Request, exc: RequestValidationError):
    fields = []
    for e in exc.errors():
        loc = [str(x) for x in e.get("loc", []) if x not in ("body", "query", "path")]
        fields.append({"field": ".".join(loc), "message": e.get("msg", "Invalid value").replace("Value error, ", "")})
    msg = fields[0]["message"] if fields else "Some fields are invalid."
    return JSONResponse(status_code=422, content=format_error_response("VALIDATION_ERROR", msg, {"fields": fields}))


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=format_error_response("INTERNAL_SERVER_ERROR", "Something went wrong on our side. Please try again.",
                                      {"detail": str(exc)} if settings.DEBUG else None),
    )


app.include_router(api_router)


@app.get("/")
async def root():
    return {"app": "NutriAI", "status": "online", "docs": "/docs", "api": "/api/v1"}
