"""
AgentVerse — LLM Provider Factory
"""
from __future__ import annotations

from typing import Any

from core.config import settings
from providers.base import BaseLLMProvider


_PROVIDER_REGISTRY: dict[str, type[BaseLLMProvider]] = {}


def register_provider(name: str):
    """Decorator to register a provider class."""
    def decorator(cls: type[BaseLLMProvider]):
        _PROVIDER_REGISTRY[name] = cls
        return cls
    return decorator


def _load_defaults() -> None:
    """Lazily import all providers to populate the registry."""
    if _PROVIDER_REGISTRY:
        return
    from providers.openai import OpenAIProvider
    from providers.anthropic import AnthropicProvider
    from providers.gemini import GeminiProvider
    from providers.groq import GroqProvider, OllamaProvider

    _PROVIDER_REGISTRY.update({
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "gemini": GeminiProvider,
        "groq": GroqProvider,
        "ollama": OllamaProvider,
    })


def get_provider(
    provider_name: str | None = None,
    model: str | None = None,
    **kwargs: Any,
) -> BaseLLMProvider:
    """
    Factory function: returns an initialised LLM provider.

    Usage:
        provider = get_provider("openai", model="gpt-4o")
        provider = get_provider()  # uses DEFAULT_LLM_PROVIDER from config
    """
    _load_defaults()
    name = (provider_name or settings.default_llm_provider).lower()

    if name not in _PROVIDER_REGISTRY:
        raise ValueError(
            f"Unknown provider '{name}'. Available: {list(_PROVIDER_REGISTRY.keys())}"
        )

    cls = _PROVIDER_REGISTRY[name]
    return cls(model=model, **kwargs)


def get_embedding_provider() -> BaseLLMProvider:
    """Return the provider used for embeddings (always OpenAI text-embedding-3-large)."""
    return get_provider("openai")


def list_providers() -> list[str]:
    _load_defaults()
    return list(_PROVIDER_REGISTRY.keys())
