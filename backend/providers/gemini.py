"""
AgentVerse — Google Gemini Provider
"""
from __future__ import annotations

from typing import Any, AsyncIterator, Dict, List, Optional

import google.generativeai as genai

from core.config import settings
from providers.base import BaseLLMProvider, LLMResponse


class GeminiProvider(BaseLLMProvider):
    provider_name = "gemini"
    default_model = "gemini-2.0-flash"

    def __init__(self, model: str | None = None, **kwargs: Any):
        super().__init__(model, **kwargs)
        genai.configure(api_key=settings.google_api_key)
        self._model_client = genai.GenerativeModel(self.model)

    def _convert_messages(self, messages: List[Dict[str, str]]) -> tuple[str, list]:
        system = ""
        history = []
        last_user = None
        for m in messages:
            role = m["role"]
            content = m["content"]
            if role == "system":
                system = content
            elif role == "user":
                last_user = content
                history.append({"role": "user", "parts": [content]})
            elif role == "assistant":
                history.append({"role": "model", "parts": [content]})
        return system, history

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
        _, history = self._convert_messages(messages)
        last_content = history[-1]["parts"][0] if history else ""
        prior = history[:-1]

        gen_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        chat = self._model_client.start_chat(history=prior)
        response = await chat.send_message_async(last_content, generation_config=gen_config)
        return LLMResponse(
            content=response.text,
            prompt_tokens=0,
            completion_tokens=0,
            model=self.model,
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
        _, history = self._convert_messages(messages)
        last_content = history[-1]["parts"][0] if history else ""
        prior = history[:-1]
        gen_config = genai.GenerationConfig(temperature=temperature, max_output_tokens=max_tokens)
        chat = self._model_client.start_chat(history=prior)
        async for chunk in await chat.send_message_async(last_content, generation_config=gen_config, stream=True):
            if chunk.text:
                yield chunk.text

    async def embed(self, text: str) -> List[float]:
        result = await genai.embed_content_async(
            model="models/text-embedding-004",
            content=text,
        )
        return result["embedding"]

    def get_langchain_llm(self) -> Any:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=self.model, google_api_key=settings.google_api_key)
