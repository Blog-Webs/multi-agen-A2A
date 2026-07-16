"""
AgentVerse — Groq Provider (ultra-fast inference)
"""
from __future__ import annotations

from typing import Any, AsyncIterator, Dict, List, Optional

from groq import AsyncGroq

from core.config import settings
from providers.base import BaseLLMProvider, LLMResponse


class GroqProvider(BaseLLMProvider):
    provider_name = "groq"
    default_model = "llama-3.3-70b-versatile"

    def __init__(self, model: str | None = None, **kwargs: Any):
        super().__init__(model, **kwargs)
        self._client = AsyncGroq(api_key=settings.groq_api_key)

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
        params: Dict[str, Any] = dict(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        if tools:
            params["tools"] = tools
        response = await self._client.chat.completions.create(**params)
        choice = response.choices[0]
        return LLMResponse(
            content=choice.message.content or "",
            prompt_tokens=response.usage.prompt_tokens,
            completion_tokens=response.usage.completion_tokens,
            model=response.model,
            raw=response,
        )

    async def stream(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        stream = await self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta

    async def embed(self, text: str) -> List[float]:
        # Groq doesn't have embeddings — fall back to OpenAI
        from providers.openai import OpenAIProvider
        return await OpenAIProvider().embed(text)

    def get_langchain_llm(self) -> Any:
        from langchain_groq import ChatGroq
        return ChatGroq(model=self.model, api_key=settings.groq_api_key)


class OllamaProvider(BaseLLMProvider):
    """Local Ollama provider for on-premise / offline deployments."""
    provider_name = "ollama"
    default_model = "llama3.2"

    def __init__(self, model: str | None = None, **kwargs: Any):
        super().__init__(model, **kwargs)
        self._base_url = settings.ollama_base_url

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
        import httpx
        async with httpx.AsyncClient(base_url=self._base_url) as client:
            response = await client.post(
                "/api/chat",
                json={"model": self.model, "messages": messages, "stream": False},
                timeout=120,
            )
            data = response.json()
            return LLMResponse(content=data["message"]["content"], model=self.model, raw=data)

    async def stream(
        self,
        messages: List[Dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        import httpx, json
        async with httpx.AsyncClient(base_url=self._base_url, timeout=120) as client:
            async with client.stream("POST", "/api/chat", json={"model": self.model, "messages": messages, "stream": True}) as response:
                async for line in response.aiter_lines():
                    if line:
                        data = json.loads(line)
                        if content := data.get("message", {}).get("content"):
                            yield content

    async def embed(self, text: str) -> List[float]:
        import httpx
        async with httpx.AsyncClient(base_url=self._base_url) as client:
            response = await client.post(
                "/api/embeddings",
                json={"model": self.model, "prompt": text},
                timeout=60,
            )
            return response.json()["embedding"]

    def get_langchain_llm(self) -> Any:
        from langchain_community.llms import Ollama
        return Ollama(model=self.model, base_url=self._base_url)
