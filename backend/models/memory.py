"""
AgentVerse — Memory Models
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Float, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from database.postgres import Base


class MemoryType(str, Enum):
    SHORT_TERM = "short_term"    # Redis
    CONVERSATION = "conversation" # PostgreSQL
    SEMANTIC = "semantic"         # Qdrant
    DOCUMENT = "document"         # MongoDB


class ConversationMemoryORM(Base):
    __tablename__ = "conversation_memories"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    agent_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    importance: Mapped[float] = mapped_column(Float, default=0.5)
    metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class MemoryEntry(BaseModel):
    """Generic memory entry for any memory layer."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    agent_type: Optional[str] = None
    content: str
    embedding: Optional[List[float]] = None
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    memory_type: MemoryType = MemoryType.SHORT_TERM
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None


class MemorySearchResult(BaseModel):
    entry: MemoryEntry
    score: float
    memory_type: MemoryType


class AgentContext(BaseModel):
    """Full agent context assembled from all memory layers."""
    session_id: str
    workflow_id: Optional[str] = None
    agent_type: str
    short_term: List[Dict[str, Any]] = Field(default_factory=list)
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list)
    semantic_memories: List[MemorySearchResult] = Field(default_factory=list)
    documents: List[Dict[str, Any]] = Field(default_factory=list)
    user_request: str = ""
    task_context: Dict[str, Any] = Field(default_factory=dict)
