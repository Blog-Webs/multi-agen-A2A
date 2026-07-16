"""
AgentVerse — LLM Provider Base (Abstract Interface)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, List, Optional


class LLMMessage(dict):
    """Simple typed dict for messages: {"role": str, "content": str}"""
    pass


class LLMResponse:
    def __init__(
        self,
        content: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        model: str = "",
        raw: Any = None,
    ):
        self.content = content
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.total_tokens = prompt_tokens + completion_tokens
        self.model = model
        self.raw = raw


class BaseLLMProvider(ABC):
    """Abstract base class for all LLM providers."""

    provider_name: str = "base"
    default_model: str = ""

    def __init__(self, model: str | None = None, **kwargs: Any):
        self.model = model or self.default_model
        self.config = kwargs

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """Send a chat completion request and return the full response."""

    @abstractmethod
    async def stream(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        """Stream tokens from the model."""

    @abstractmethod
    async def embed(self, text: str) -> List[float]:
        """Generate an embedding vector for the given text."""

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Default batch embedding (calls embed serially). Override for efficiency."""
        results = []
        for text in texts:
            results.append(await self.embed(text))
        return results

    def get_langchain_llm(self) -> Any:
        """Return a LangChain-compatible LLM instance for use in LangGraph."""
        raise NotImplementedError(f"{self.provider_name} does not implement get_langchain_llm")
