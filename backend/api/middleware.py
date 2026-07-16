"""
AgentVerse — API Middleware
"""
from __future__ import annotations

import time
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from core.logging import get_logger

log = get_logger("http")


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Any) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid4()))
        t0 = time.time()
        
        # We bind the request ID to the structlog context for this request
        import structlog
        structlog.contextvars.bind_contextvars(request_id=request_id)
        
        log.info(
            "request_started",
            method=request.method,
            path=request.url.path,
            client=request.client.host if request.client else None
        )
        
        try:
            response = await call_next(request)
            process_time = time.time() - t0
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)
            
            log.info(
                "request_finished",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                process_time_ms=round(process_time * 1000, 2),
            )
            return response
            
        except Exception as e:
            process_time = time.time() - t0
            log.error(
                "request_failed",
                method=request.method,
                path=request.url.path,
                error=str(e),
                process_time_ms=round(process_time * 1000, 2),
                exc_info=True
            )
            raise
        finally:
            structlog.contextvars.clear_contextvars()
