"""
AgentVerse — Workflow Model (ORM + Pydantic)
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


class WorkflowStatus(str, Enum):
    PENDING = "pending"
    PLANNING = "planning"
    RUNNING = "running"
    PAUSED = "paused"
    AWAITING_HUMAN = "awaiting_human"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkflowORM(Base):
    __tablename__ = "workflows"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    user_request: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(100), default=WorkflowStatus.PENDING.value)
    plan: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    agent_sequence: Mapped[List[str]] = mapped_column(JSON, default=list)
    results: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    final_output: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    artifacts: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(default=0)
    token_usage: Mapped[Dict[str, int]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class WorkflowRead(BaseModel):
    id: uuid.UUID
    session_id: str
    title: str
    user_request: str
    status: WorkflowStatus
    agent_sequence: List[str]
    final_output: Optional[str] = None
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)
    error: Optional[str] = None
    token_usage: Dict[str, int] = Field(default_factory=dict)
    created_at: datetime
    completed_at: Optional[datetime] = None
    model_config = {"from_attributes": True}


class WorkflowGraphNode(BaseModel):
    id: str
    type: str  # agent type
    label: str
    status: str = "idle"
    duration_ms: Optional[float] = None
    position: Dict[str, float] = Field(default_factory=lambda: {"x": 0, "y": 0})

class WorkflowGraphEdge(BaseModel):
    id: str
    source: str
    target: str
    animated: bool = False
    label: Optional[str] = None

class WorkflowGraph(BaseModel):
    workflow_id: str
    nodes: List[WorkflowGraphNode]
    edges: List[WorkflowGraphEdge]
    status: WorkflowStatus
