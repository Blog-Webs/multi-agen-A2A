"""
AgentVerse — Base Tool Interface
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from pydantic import BaseModel


class ToolInput(BaseModel):
    """Override in each tool to define typed inputs."""
    pass


class ToolOutput(BaseModel):
    success: bool
    result: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = {}


class BaseTool(ABC):
    """Abstract base for all AgentVerse tools."""

    name: str = "base_tool"
    description: str = "Base tool"
    category: str = "general"

    @abstractmethod
    async def execute(self, **kwargs: Any) -> ToolOutput:
        """Execute the tool with the given inputs."""

    def schema(self) -> Dict[str, Any]:
        """Return OpenAI function-calling compatible tool schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self._parameters_schema(),
            },
        }

    def _parameters_schema(self) -> Dict[str, Any]:
        """Override to provide JSON Schema for parameters."""
        return {"type": "object", "properties": {}, "required": []}

    async def safe_execute(self, **kwargs: Any) -> ToolOutput:
        """Wraps execute with error handling."""
        try:
            return await self.execute(**kwargs)
        except Exception as e:
            return ToolOutput(success=False, error=str(e))
