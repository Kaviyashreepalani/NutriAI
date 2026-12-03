from typing import AsyncGenerator

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

# Base class for SQLAlchemy models
Base = declarative_base()

async_db_url = settings.async_database_url
sync_db_url = settings.sync_database_url

_async_connect_args = {}
if "asyncpg" in async_db_url:
    # statement_cache_size=0 keeps asyncpg compatible with Supabase's transaction pooler (pgbouncer).
    _async_connect_args = {"timeout": 10.0, "command_timeout": 30.0, "statement_cache_size": 0}

async_engine = create_async_engine(
    async_db_url,
    echo=False,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    connect_args=_async_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

# Synchronous engine for seed scripts and migrations
sync_engine = create_engine(
    sync_db_url,
    echo=False,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 10} if "psycopg2" in sync_db_url else {},
)

SyncSessionLocal = sessionmaker(bind=sync_engine, autoflush=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Request-scoped session. Errors propagate normally (they are never swallowed here),
    and any uncommitted work is rolled back when the request ends."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def check_database() -> bool:
    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
