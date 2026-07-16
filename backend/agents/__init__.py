"""AgentVerse — agents package with agent registry."""
from __future__ import annotations
from typing import Dict, Type
from agents.base import BaseAgent
from models.agent import AgentType


_AGENT_REGISTRY: Dict[AgentType, Type[BaseAgent]] = {}


def _load_registry() -> None:
    if _AGENT_REGISTRY:
        return
    from agents.supervisor import SupervisorAgent
    from agents.planner import PlannerAgent, ResearchAgent, WriterAgent, CoderAgent, ReviewerAgent
    from agents.memory_agent import (
        MemoryAgent, ToolAgent, BrowserAgent, FileAgent,
        ImageAgent, PresentationAgent, EmailAgent, CalendarAgent,
    )
    _AGENT_REGISTRY.update({
        AgentType.SUPERVISOR: SupervisorAgent,
        AgentType.PLANNER: PlannerAgent,
        AgentType.RESEARCH: ResearchAgent,
        AgentType.WRITER: WriterAgent,
        AgentType.CODER: CoderAgent,
        AgentType.REVIEWER: ReviewerAgent,
        AgentType.MEMORY: MemoryAgent,
        AgentType.TOOL: ToolAgent,
        AgentType.BROWSER: BrowserAgent,
        AgentType.FILE: FileAgent,
        AgentType.IMAGE: ImageAgent,
        AgentType.PRESENTATION: PresentationAgent,
        AgentType.EMAIL: EmailAgent,
        AgentType.CALENDAR: CalendarAgent,
    })


def get_agent_class(agent_type: AgentType | str) -> Type[BaseAgent]:
    _load_registry()
    if isinstance(agent_type, str):
        agent_type = AgentType(agent_type)
    return _AGENT_REGISTRY[agent_type]


def create_agent(agent_type: AgentType | str, **kwargs) -> BaseAgent:
    cls = get_agent_class(agent_type)
    return cls(**kwargs)


def list_agent_types() -> list[str]:
    _load_registry()
    return [t.value for t in _AGENT_REGISTRY.keys()]
