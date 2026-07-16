"""
AgentVerse — Anthropic Provider
"""
from __future__ import annotations

from typing import Any, AsyncIterator, Dict, List, Optional

import anthropic as anthropic_sdk

from core.config import settings
from providers.base import BaseLLMProvider, LLMResponse


class AnthropicProvider(BaseLLMProvider):
    provider_name = "anthropic"
    default_model = "claude-3-5-sonnet-20241022"

    def __init__(self, model: str | None = None, **kwargs: Any):
        super().__init__(model, **kwargs)
        self._client = anthropic_sdk.AsyncAnthropic(api_key=settings.anthropic_api_key)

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
        # Separate system message
        system = ""
        chat_messages = []
        for m in messages:
            if m["role"] == "system":
                system = m["content"]
            else:
                chat_messages.append(m)

        params: Dict[str, Any] = dict(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=chat_messages,
        )
        if system:
            params["system"] = system
        if tools:
            params["tools"] = tools

        response = await self._client.messages.create(**params)
        content = response.content[0].text if response.content else ""
        return LLMResponse(
            content=content,
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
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
        system = ""
        chat_messages = []
        for m in messages:
            if m["role"] == "system":
                system = m["content"]
            else:
                chat_messages.append(m)

        params: Dict[str, Any] = dict(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=chat_messages,
        )
        if system:
            params["system"] = system

        async with self._client.messages.stream(**params) as stream:
            async for text in stream.text_stream:
                yield text

    async def embed(self, text: str) -> List[float]:
        # Anthropic doesn't have an embedding API — fall back to OpenAI
        from providers.openai import OpenAIProvider
        return await OpenAIProvider().embed(text)

    def get_langchain_llm(self) -> Any:
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=self.model,
            api_key=settings.anthropic_api_key,
            streaming=True,
        )
