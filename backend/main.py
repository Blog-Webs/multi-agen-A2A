"""
AgentVerse — Main FastAPI Application
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from api.middleware import LoggingMiddleware
from api.routes import api_router
from core.config import settings
from core.logging import configure_logging
from database.postgres import init_db, close_db
from database.redis import close_redis
from database.mongodb import close_mongo
from database.qdrant import close_qdrant, ensure_collection


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown events."""
    # Configure structlog
    configure_logging()
    log = structlog.get_logger("system")
    
    log.info("Starting AgentVerse Platform")
    
    # Initialize databases
    try:
        await init_db()
        await ensure_collection()
        log.info("Databases initialized successfully")
    except Exception as e:
        log.error("Failed to initialize databases", error=str(e), exc_info=True)
    
    yield
    
    log.info("Shutting down AgentVerse Platform")
    await close_db()
    await close_redis()
    await close_mongo()
    await close_qdrant()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Enterprise Multi-Agent AI Platform",
    lifespan=lifespan,
    docs_url=f"{settings.api_prefix}/docs",
    redoc_url=f"{settings.api_prefix}/redoc",
    openapi_url=f"{settings.api_prefix}/openapi.json",
)

# Middlewares
app.add_middleware(LoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/health", tags=["system"])
async def health_check():
    """System health check endpoint."""
    return {"status": "ok", "app": settings.app_name, "environment": settings.app_env}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.app_port, reload=settings.debug)
