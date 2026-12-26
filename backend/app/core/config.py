import os
from typing import List

# Constrain OpenBLAS / OpenMP threading to prevent memory allocation faults on small machines
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET = "dev-secret-key-at-least-32-chars-long-for-testing"

_DEV_ENCRYPTION_KEY = "dGhpc2lzYTMyeWVhcmxvbmctc2VjcmV0LWtleS1mb3ItZGV2"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = Field(default="development")
    # Off by default so internal error text is never sent to browsers unless explicitly enabled.
    DEBUG: bool = Field(default=False)
    SECRET_KEY: str = Field(default=_DEV_SECRET)
    ENCRYPTION_KEY: str = Field(default=_DEV_ENCRYPTION_KEY)
    ACCESS_TOKEN_TTL_HOURS: int = Field(default=24)

    # Auth: "local" = NutriAI's own email + password (bcrypt) with signed JWTs.
    # Legacy values "dev"/"supabase"/"firebase" are accepted and treated as "local".
    AUTH_PROVIDER: str = Field(default="local")
    # Seeds demo personas (with the shared DEMO_PASSWORD) so the app can be shown without sign-up.
    ENABLE_DEMO_ACCOUNTS: bool = Field(default=True)
    DEMO_PASSWORD: str = Field(default="NutriAI@2026")

    DATA_PLATFORM: str = Field(default="supabase")
    # Storage for uploaded lab reports: local (disk), s3, supabase, firebase
    STORAGE_PROVIDER: str = Field(default="local")
    LOCAL_STORAGE_DIR: str = Field(default="storage")

    DATABASE_URL: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5432/nutriai")
    DATABASE_DIRECT_URL: str = Field(default="")

    # Supabase
    SUPABASE_URL: str = Field(default="")
    SUPABASE_ANON_KEY: str = Field(default="")
    SUPABASE_SERVICE_ROLE_KEY: str = Field(default="")
    SUPABASE_JWT_SECRET: str = Field(default="")
    SUPABASE_STORAGE_BUCKET_REPORTS: str = Field(default="reports")
    SUPABASE_STORAGE_BUCKET_IMAGES: str = Field(default="product-images")

    # Firebase
    FIREBASE_PROJECT_ID: str = Field(default="")
    FIREBASE_SERVICE_ACCOUNT_PATH: str = Field(default="")
    FIREBASE_SERVICE_ACCOUNT_JSON: str = Field(default="")
    FIREBASE_STORAGE_BUCKET: str = Field(default="")

    # S3 / MinIO
    S3_ENDPOINT_URL: str = Field(default="http://localhost:9000")
    S3_ACCESS_KEY: str = Field(default="minioadmin")
    S3_SECRET_KEY: str = Field(default="minioadminpassword")
    S3_BUCKET_NAME: str = Field(default="nutriai-reports")
    S3_REGION: str = Field(default="us-east-1")

    # LLM — "auto" uses Gemini when GEMINI_API_KEY is set, otherwise Anthropic when its key is set,
    # otherwise deterministic templates (the app works fully offline).
    LLM_PROVIDER: str = Field(default="auto")
    GEMINI_API_KEY: str = Field(default="")
    # Comma-separated list, tried in order (Google retires model IDs over time).
    GEMINI_MODELS: str = Field(default="gemini-flash-lite-latest,gemini-3.5-flash-lite,gemini-3-flash-preview,gemini-flash-latest")
    ANTHROPIC_API_KEY: str = Field(default="")
    ANTHROPIC_MODEL: str = Field(default="claude-haiku-5-5")
    LLM_TIMEOUT_SECONDS: float = Field(default=25.0)

    # Speech
    SPEECH_PROVIDER: str = Field(default="mock")
    GOOGLE_APPLICATION_CREDENTIALS: str = Field(default="")
    BHASHINI_API_KEY: str = Field(default="")
    BHASHINI_USER_ID: str = Field(default="")

    # OCR
    ENABLE_LLM_OCR: bool = Field(default=True)
    OCR_CONFIDENCE_THRESHOLD: float = Field(default=0.75)
    MAX_UPLOAD_MB: int = Field(default=10)

    # Safety
    # When true, users with a "refer_to_doctor" finding may still generate a food product (with a banner).
    # Severe anaemia / out-of-scope ("blocked") is never generated regardless of this flag.
    ALLOW_GENERATION_WITH_REFERRAL: bool = Field(default=True)

    # Rate limiting (requests per minute per client IP for auth endpoints)
    AUTH_RATE_LIMIT_PER_MINUTE: int = Field(default=20)

    # Questions to the assistant per user per minute; protects the AI key's free quota.
    CHAT_RATE_LIMIT_PER_MINUTE: int = Field(default=20)

    # Set true only behind a reverse proxy that overwrites X-Forwarded-For.
    TRUST_PROXY_HEADERS: bool = Field(default=False)

    # Folder of the built web app (frontend/dist). When set, the API serves it, so one process runs everything.
    WEB_DIST_DIR: str = Field(default="")

    # CORS
    FRONTEND_URL: str = Field(default="http://localhost:5173")
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"
    )

    @property
    def parsed_allowed_origins(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    @property
    def gemini_models(self) -> List[str]:
        return [m.strip() for m in self.GEMINI_MODELS.split(",") if m.strip()]

    @property
    def sync_database_url(self) -> str:
        """psycopg2 URL used by Alembic and seed scripts."""
        url = self.DATABASE_DIRECT_URL or self.DATABASE_URL
        for prefix in ("postgresql+asyncpg://", "postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg2://" + url[len(prefix):]
        return url

    @property
    def async_database_url(self) -> str:
        url = self.DATABASE_URL
        for prefix in ("postgresql+psycopg2://", "postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+asyncpg://" + url[len(prefix):]
        return url

    def validate_runtime_configuration(self) -> None:
        """Fail fast on unsafe production configuration."""
        if self.APP_ENV == "production":
            if self.SECRET_KEY == _DEV_SECRET or "change-this" in self.SECRET_KEY or len(self.SECRET_KEY) < 32:
                raise ValueError("SECRET_KEY must be a strong random key (>= 32 chars) in production.")
            if self.ENCRYPTION_KEY == _DEV_ENCRYPTION_KEY:
                raise ValueError("ENCRYPTION_KEY must be set to your own random key in production.")
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production.")


settings = Settings()
