import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import app.db.models  # noqa: F401  (register models)
from app.api.v1.api import api_router
from app.core.config import settings
from app.core.errors import AppException, format_error_response
from app.db.session import check_database
from app.services.llm import client as llm_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("nutriai")

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "font-src 'self' data:; img-src 'self' data: blob:; connect-src 'self'; "
       "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")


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
    version="2.1.0",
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


WEB_DIST = Path(settings.WEB_DIST_DIR).resolve() if settings.WEB_DIST_DIR else None

if WEB_DIST and (WEB_DIST / "index.html").is_file():
    @app.get("/{path:path}", include_in_schema=False)
    async def web_app(path: str):
        """Serves the built web app; unknown page paths return index.html so deep links and refresh work."""
        if path == "api" or path.startswith("api/"):
            raise StarletteHTTPException(status_code=404, detail="Not found")
        target = (WEB_DIST / path).resolve()
        if path and target.is_relative_to(WEB_DIST) and target.is_file():
            cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "public, max-age=3600"
            return FileResponse(target, headers={"Cache-Control": cache})
        if path.startswith("assets/"):  # a missing script must be a 404, not an HTML page
            raise StarletteHTTPException(status_code=404, detail="Not found")
        return FileResponse(WEB_DIST / "index.html", headers={"Cache-Control": "no-cache", "Content-Security-Policy": CSP})
else:
    @app.get("/")
    async def root():
        return {"app": "NutriAI", "status": "online", "docs": "/docs", "api": "/api/v1"}
