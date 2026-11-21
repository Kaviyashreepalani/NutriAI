import socket
import time
from urllib.parse import urlparse
from typing import AsyncGenerator, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

# Base class for SQLAlchemy models
Base = declarative_base()

# Prepare URLs for async and sync engines
raw_url = settings.DATABASE_URL
if raw_url.startswith("postgresql://"):
    async_db_url = raw_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    sync_db_url = raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
elif raw_url.startswith("postgresql+asyncpg://"):
    async_db_url = raw_url
    sync_db_url = raw_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://", 1)
elif raw_url.startswith("sqlite"):
    async_db_url = "sqlite+aiosqlite:///./test.db" if not raw_url.startswith("sqlite+aiosqlite") else raw_url
    sync_db_url = "sqlite:///./test.db"
else:
    async_db_url = raw_url
    sync_db_url = raw_url

_last_db_check: float = 0.0
_cached_db_up: bool = False

def is_db_reachable(timeout: float = 2.0) -> bool:
    """Fast non-blocking socket probe to verify if the configured database host is listening."""
    global _last_db_check, _cached_db_up
    now = time.time()
    # Cache reachable status for 10 seconds to avoid repeating socket connect per request
    if now - _last_db_check < 10.0:
        return _cached_db_up

    try:
        parsed = urlparse(raw_url.replace("postgresql+asyncpg://", "http://").replace("postgresql://", "http://"))
        host = parsed.hostname or "localhost"
        port = parsed.port or 5432
        with socket.create_connection((host, port), timeout=timeout):
            _cached_db_up = True
            _last_db_check = now
            return True
    except OSError:
        _cached_db_up = False
        _last_db_check = now
        return False

# Connect arguments with strict 5-second timeouts to prevent event-loop hangs
async_connect_args = {}
sync_connect_args = {}
if "postgresql+asyncpg" in async_db_url:
    async_connect_args = {"timeout": 5.0, "command_timeout": 5.0}
if "postgresql" in sync_db_url:
    sync_connect_args = {"connect_timeout": 5}

# Async Engine for FastAPI Request Lifecycle
async_engine = create_async_engine(
    async_db_url,
    echo=False,
    future=True,
    pool_pre_ping=True,
    connect_args=async_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Synchronous Engine for Seed Scripts and Migrations
sync_engine = create_engine(
    sync_db_url,
    echo=False,
    future=True,
    pool_pre_ping=True,
    connect_args=sync_connect_args,
)

SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[Optional[AsyncSession], None]:
    """Dependency that yields an async database session without blocking socket checks."""
    try:
        async with AsyncSessionLocal() as session:
            yield session
    except Exception:
        yield None

