"""
AgentVerse — Message Models (ORM + Pydantic)
Covers chat messages, workflow events, and streaming chunks.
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


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    AGENT = "agent"
    TOOL = "tool"


class MessageORM(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    workflow_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    agent_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    token_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class MessageRead(BaseModel):
    id: uuid.UUID
    session_id: str
    workflow_id: Optional[str] = None
    role: MessageRole
    content: str
    agent_type: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    token_count: int = 0
    created_at: datetime
    model_config = {"from_attributes": True}

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=32000)
    session_id: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    stream: bool = True

class ChatResponse(BaseModel):
    session_id: str
    workflow_id: str
    message: str
    agent_outputs: List[Dict[str, Any]] = Field(default_factory=list)
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)
    execution_time_ms: float = 0.0

class StreamingChunk(BaseModel):
    """SSE/WebSocket streaming chunk."""
    type: str  # text | agent_start | agent_end | tool_call | error | done
    content: str = ""
    agent_type: Optional[str] = None
    workflow_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
