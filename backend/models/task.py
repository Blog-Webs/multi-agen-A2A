"""
AgentVerse — Task & Result Models (Pydantic)
All inter-agent communication uses these typed models.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    AWAITING_HUMAN = "awaiting_human"


class Task(BaseModel):
    """Structured task passed between agents."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    workflow_id: str
    parent_task_id: Optional[str] = None
    assigned_agent: str  # agent type name
    title: str
    description: str
    context: Dict[str, Any] = Field(default_factory=dict)
    inputs: Dict[str, Any] = Field(default_factory=dict)
    required_tools: List[str] = Field(default_factory=list)
    priority: int = Field(default=5, ge=1, le=10)
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    deadline: Optional[datetime] = None


class TaskResult(BaseModel):
    """Structured result from any agent."""
    task_id: str
    workflow_id: str
    agent_type: str
    status: TaskStatus
    output: Dict[str, Any] = Field(default_factory=dict)
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)  # files, images, etc.
    error: Optional[str] = None
    retry_count: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0
    token_usage: Dict[str, int] = Field(default_factory=dict)  # prompt/completion/total
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)


class ResearchResult(TaskResult):
    """Specialised result from Research Agent."""
    sources: List[Dict[str, str]] = Field(default_factory=list)
    summary: str = ""
    key_findings: List[str] = Field(default_factory=list)
    raw_content: str = ""


class CodeResult(TaskResult):
    """Specialised result from Coding Agent."""
    language: str = ""
    code: str = ""
    explanation: str = ""
    tests: str = ""
    execution_output: Optional[str] = None
    execution_success: Optional[bool] = None


class ReviewResult(TaskResult):
    """Specialised result from Reviewer Agent."""
    approved: bool = False
    score: float = Field(default=0.0, ge=0.0, le=10.0)
    feedback: str = ""
    suggestions: List[str] = Field(default_factory=list)
    issues: List[str] = Field(default_factory=list)


class ExecutionStatus(BaseModel):
    """Real-time workflow execution status broadcast over WebSocket."""
    workflow_id: str
    status: str
    active_agents: List[str] = Field(default_factory=list)
    completed_agents: List[str] = Field(default_factory=list)
    failed_agents: List[str] = Field(default_factory=list)
    progress: float = Field(default=0.0, ge=0.0, le=1.0)
    current_task: Optional[str] = None
    message: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
