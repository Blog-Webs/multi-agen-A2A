"""
AgentVerse — BaseAgent Abstract Class
Every specialized agent inherits from this.
"""
from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Dict, List, Optional

from models.agent import AgentConfig, AgentType, AgentStatus, AgentExecutionLog
from models.memory import AgentContext
from models.task import Task, TaskResult, TaskStatus
from providers.factory import get_provider
from providers.base import BaseLLMProvider
from tools.base import BaseTool
from tools import get_all_tools
from core.logging import AgentLogger


class BaseAgent(ABC):
    """
    Abstract base for all AgentVerse agents.

    Subclasses must implement:
      - agent_type: AgentType
      - system_prompt: str
      - capabilities: List[str]
      - default_tools: List[str]
      - execute(task) -> TaskResult
    """

    agent_type: AgentType = AgentType.TOOL
    system_prompt: str = "You are a helpful AI agent."
    capabilities: List[str] = []
    default_tools: List[str] = []

    def __init__(
        self,
        agent_id: str | None = None,
        workflow_id: str | None = None,
        llm_provider: str = "openai",
        llm_model: str | None = None,
        config: AgentConfig | None = None,
    ):
        self.agent_id = agent_id or str(uuid.uuid4())
        self.workflow_id = workflow_id
        self.config = config or AgentConfig()
        self.status = AgentStatus.IDLE
        self._provider: BaseLLMProvider = get_provider(llm_provider, model=llm_model)
        self._log = AgentLogger(self.agent_id, self.agent_type.value, workflow_id)
        self._execution_logs: List[AgentExecutionLog] = []
        self._started_at: datetime | None = None

    # ── Public Interface ──────────────────────────────────────

    @abstractmethod
    async def execute(self, task: Task, context: AgentContext | None = None) -> TaskResult:
        """Main execution entry point for the agent."""

    async def stream_execute(
        self, task: Task, context: AgentContext | None = None
    ) -> AsyncIterator[str]:
        """Optional: stream tokens during execution. Override for streaming agents."""
        result = await self.execute(task, context)
        yield result.output.get("content", str(result.output))

    # ── LLM Helpers ──────────────────────────────────────────

    async def chat(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        tools: List[Dict[str, Any]] | None = None,
    ) -> str:
        """Call the LLM and return the content string. Logs usage."""
        t0 = time.monotonic()
        response = await self._provider.chat(
            messages,
            temperature=temperature or self.config.temperature,
            max_tokens=max_tokens or self.config.max_tokens,
            tools=tools,
        )
        duration_ms = (time.monotonic() - t0) * 1000
        self._log_event(
            "llm_call",
            model=self._provider.model,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            duration_ms=duration_ms,
        )
        self._log.llm_response(self._provider.model, response.completion_tokens)
        return response.content

    async def stream_chat(
        self, messages: List[Dict[str, str]], **kwargs: Any
    ) -> AsyncIterator[str]:
        async for token in self._provider.stream(messages, **kwargs):
            yield token

    def build_messages(
        self,
        user_content: str,
        history: List[Dict[str, str]] | None = None,
        extra_system: str | None = None,
    ) -> List[Dict[str, str]]:
        """Assemble the messages list for the LLM."""
        system = self.system_prompt
        if extra_system:
            system += f"\n\n{extra_system}"
        messages = [{"role": "system", "content": system}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user_content})
        return messages

    # ── Tool Execution ────────────────────────────────────────

    async def use_tool(self, tool_name: str, **kwargs: Any) -> Any:
        """Call a registered tool and log the result."""
        all_tools = get_all_tools()
        tool: BaseTool | None = all_tools.get(tool_name)
        if not tool:
            self._log.tool_call(tool_name, kwargs)
            return {"error": f"Tool '{tool_name}' not found"}

        self._log.tool_call(tool_name, kwargs)
        t0 = time.monotonic()
        result = await tool.safe_execute(**kwargs)
        duration_ms = (time.monotonic() - t0) * 1000
        self._log.tool_result(tool_name, result.success, len(str(result.result or "")))
        self._log_event("tool_call", tool=tool_name, success=result.success, duration_ms=duration_ms)
        return result.result if result.success else {"error": result.error}

    def get_tool_schemas(self, tool_names: List[str] | None = None) -> List[Dict[str, Any]]:
        """Return OpenAI-compatible schemas for specified tools."""
        all_tools = get_all_tools()
        names = tool_names or self.default_tools
        return [all_tools[n].schema() for n in names if n in all_tools]

    # ── Status & Logging ─────────────────────────────────────

    def _set_status(self, status: AgentStatus) -> None:
        self.status = status
        if status == AgentStatus.RUNNING:
            self._started_at = datetime.now(timezone.utc)

    def _log_event(self, event_type: str, **data: Any) -> None:
        entry = AgentExecutionLog(
            agent_id=self.agent_id,
            workflow_id=self.workflow_id or "",
            event_type=event_type,
            data=data,
        )
        self._execution_logs.append(entry)

    def get_logs(self) -> List[AgentExecutionLog]:
        return list(self._execution_logs)

    def _make_result(
        self,
        task: Task,
        output: Dict[str, Any],
        status: TaskStatus = TaskStatus.COMPLETED,
        artifacts: List[Dict[str, Any]] | None = None,
        error: str | None = None,
    ) -> TaskResult:
        return TaskResult(
            task_id=task.id,
            workflow_id=task.workflow_id,
            agent_type=self.agent_type.value,
            status=status,
            output=output,
            artifacts=artifacts or [],
            error=error,
            started_at=self._started_at,
            completed_at=datetime.now(timezone.utc),
        )
