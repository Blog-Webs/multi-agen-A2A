"""
AgentVerse — LangGraph Workflow State
"""
from __future__ import annotations

import operator
from datetime import datetime, timezone
from typing import Annotated, Any, Dict, List, Optional

from langgraph.graph import MessagesState
from pydantic import BaseModel, Field


class WorkflowState(BaseModel):
    """
    The shared state that flows through the entire LangGraph workflow.
    Every node reads from and writes to this state.
    """
    # Identity
    workflow_id: str
    session_id: str
    user_id: Optional[str] = None

    # Input
    user_request: str
    context: Dict[str, Any] = Field(default_factory=dict)

    # Supervisor plan
    plan: Optional[Dict[str, Any]] = None
    agent_sequence: List[str] = Field(default_factory=list)
    current_step_index: int = 0

    # Agent results (accumulated)
    agent_results: Dict[str, Any] = Field(default_factory=dict)
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)

    # Final output
    final_output: Optional[str] = None

    # Status tracking
    status: str = "pending"
    active_agent: Optional[str] = None
    completed_agents: List[str] = Field(default_factory=list)
    failed_agents: List[str] = Field(default_factory=list)

    # Retries
    retry_count: int = 0
    max_retries: int = 3

    # Token tracking
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0

    # Timestamps
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Error
    error: Optional[str] = None

    # Streaming messages (for UI updates)
    messages: List[Dict[str, Any]] = Field(default_factory=list)

    def add_agent_result(self, agent_type: str, result: Any) -> None:
        self.agent_results[agent_type] = result
        if agent_type not in self.completed_agents:
            self.completed_agents.append(agent_type)

    def get_next_agent(self) -> Optional[str]:
        if self.current_step_index < len(self.agent_sequence):
            return self.agent_sequence[self.current_step_index]
        return None

    def advance_step(self) -> None:
        self.current_step_index += 1

    model_config = {"arbitrary_types_allowed": True}
