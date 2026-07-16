"""
AgentVerse — Agent Models (ORM + Pydantic)
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.postgres import Base


class AgentType(str, Enum):
    SUPERVISOR = "supervisor"
    PLANNER = "planner"
    RESEARCH = "research"
    WRITER = "writer"
    CODER = "coder"
    REVIEWER = "reviewer"
    MEMORY = "memory"
    TOOL = "tool"
    BROWSER = "browser"
    FILE = "file"
    IMAGE = "image"
    PRESENTATION = "presentation"
    EMAIL = "email"
    CALENDAR = "calendar"


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


# ── ORM ───────────────────────────────────────────────────────
class AgentORM(Base):
    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    agent_type: Mapped[str] = mapped_column(String(100), nullable=False)
    llm_provider: Mapped[str] = mapped_column(String(100), default="openai")
    llm_model: Mapped[str] = mapped_column(String(255), default="gpt-4o")
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    capabilities: Mapped[List[str]] = mapped_column(JSON, default=list)
    available_tools: Mapped[List[str]] = mapped_column(JSON, default=list)
    config: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


# ── Pydantic ──────────────────────────────────────────────────
class AgentConfig(BaseModel):
    """Per-agent runtime configuration."""
    max_iterations: int = 10
    timeout_seconds: int = 300
    max_retries: int = 3
    temperature: float = 0.7
    max_tokens: int = 4096
    stream: bool = True

class AgentRead(BaseModel):
    id: uuid.UUID
    name: str
    agent_type: AgentType
    llm_provider: str
    llm_model: str
    system_prompt: str
    capabilities: List[str]
    available_tools: List[str]
    config: Dict[str, Any]
    is_active: bool
    created_at: datetime
    model_config = {"from_attributes": True}

class AgentStatusUpdate(BaseModel):
    agent_id: str
    workflow_id: str
    status: AgentStatus
    current_task: Optional[str] = None
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class AgentExecutionLog(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str
    workflow_id: str
    event_type: str  # decision | tool_call | llm_call | memory_update | transition | error
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: Dict[str, Any] = Field(default_factory=dict)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    duration_ms: float = 0.0
