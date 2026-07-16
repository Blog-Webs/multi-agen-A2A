"""
AgentVerse — PostgreSQL async connection via SQLAlchemy 2.0
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base for all ORM models."""
    pass


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            settings.database_url,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            echo=settings.debug,
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    return _session_factory


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Async context manager that yields a DB session and handles commit/rollback."""
    async with get_session_factory()() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Create all tables on startup (dev mode). Use Alembic for production."""
    engine = get_engine()
    async with engine.begin() as conn:
        # Import all models so they register with Base.metadata
        from models import agent, memory, message, task, user, workflow  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
    log.info("PostgreSQL tables initialised")


async def close_db() -> None:
    global _engine
    if _engine:
        await _engine.dispose()
        _engine = None
    log.info("PostgreSQL engine closed")


# FastAPI dependency
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with get_db_session() as session:
        yield session
