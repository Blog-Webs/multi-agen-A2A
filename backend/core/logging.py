"""
AgentVerse — Structured Logging
Uses structlog for JSON-formatted, level-aware logging.
Every agent decision, tool call, and workflow transition is logged here.
"""
from __future__ import annotations

import logging
import sys
from typing import Any

import structlog

from core.config import settings


def configure_logging() -> None:
    """Configure structlog for the entire application."""
    log_level = logging.DEBUG if settings.debug else logging.INFO

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if settings.app_env == "production":
        # JSON lines in production
        shared_processors.append(structlog.processors.format_exc_info)
        renderer = structlog.processors.JSONRenderer()
    else:
        # Human-readable in development
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    # Silence noisy third-party loggers
    for noisy in ("httpcore", "httpx", "urllib3", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a named logger instance."""
    return structlog.get_logger(name)


# Agent-specific log helpers
class AgentLogger:
    """Contextual logger for agents with structured fields."""

    def __init__(self, agent_id: str, agent_type: str, workflow_id: str | None = None):
        self._log = get_logger("agent").bind(
            agent_id=agent_id,
            agent_type=agent_type,
            workflow_id=workflow_id,
        )

    def decision(self, action: str, reasoning: str, **kwargs: Any) -> None:
        self._log.info("agent_decision", action=action, reasoning=reasoning, **kwargs)

    def tool_call(self, tool_name: str, inputs: dict, **kwargs: Any) -> None:
        self._log.info("tool_call", tool=tool_name, inputs=inputs, **kwargs)

    def tool_result(self, tool_name: str, success: bool, output_size: int, **kwargs: Any) -> None:
        self._log.info("tool_result", tool=tool_name, success=success, output_size=output_size, **kwargs)

    def llm_call(self, model: str, prompt_tokens: int, **kwargs: Any) -> None:
        self._log.info("llm_call", model=model, prompt_tokens=prompt_tokens, **kwargs)

    def llm_response(self, model: str, completion_tokens: int, **kwargs: Any) -> None:
        self._log.info("llm_response", model=model, completion_tokens=completion_tokens, **kwargs)

    def memory_update(self, memory_type: str, operation: str, **kwargs: Any) -> None:
        self._log.info("memory_update", memory_type=memory_type, operation=operation, **kwargs)

    def workflow_transition(self, from_state: str, to_state: str, **kwargs: Any) -> None:
        self._log.info("workflow_transition", from_state=from_state, to_state=to_state, **kwargs)

    def retry(self, attempt: int, max_attempts: int, error: str, **kwargs: Any) -> None:
        self._log.warning("agent_retry", attempt=attempt, max_attempts=max_attempts, error=error, **kwargs)

    def error(self, message: str, exc_info: bool = False, **kwargs: Any) -> None:
        self._log.error(message, exc_info=exc_info, **kwargs)
