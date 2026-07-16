"""
AgentVerse — Core Configuration
Centralised settings loaded from environment variables via pydantic-settings.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List, Literal, Optional

from pydantic import AnyUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────
    app_name: str = "AgentVerse"
    app_env: Literal["development", "staging", "production"] = "development"
    app_port: int = 8000
    secret_key: str = "change-me-in-production"
    debug: bool = True
    api_prefix: str = "/api/v1"

    # ── CORS ─────────────────────────────────────────────────
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    # ── PostgreSQL ───────────────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "agentverse"
    postgres_user: str = "agentverse"
    postgres_password: str = "agentverse_password"
    database_url: str = "postgresql+asyncpg://agentverse:agentverse_password@localhost:5432/agentverse"

    # ── Redis ────────────────────────────────────────────────
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: Optional[str] = None
    redis_url: str = "redis://localhost:6379/0"

    # ── MongoDB ──────────────────────────────────────────────
    mongodb_host: str = "localhost"
    mongodb_port: int = 27017
    mongodb_db: str = "agentverse"
    mongodb_user: str = "agentverse"
    mongodb_password: str = "agentverse_password"
    mongodb_url: str = "mongodb://agentverse:agentverse_password@localhost:27017/agentverse"

    # ── Qdrant ───────────────────────────────────────────────
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_api_key: Optional[str] = None
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection_name: str = "agentverse_memory"

    # ── LLM Providers ────────────────────────────────────────
    default_llm_provider: str = "openai"

    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o"
    openai_embedding_model: str = "text-embedding-3-large"
    openai_embedding_dimensions: int = 3072

    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-3-5-sonnet-20241022"

    google_api_key: Optional[str] = None
    gemini_model: str = "gemini-2.0-flash"

    groq_api_key: Optional[str] = None
    groq_model: str = "llama-3.3-70b-versatile"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # ── LangSmith ────────────────────────────────────────────
    langchain_tracing_v2: bool = False
    langchain_api_key: Optional[str] = None
    langchain_project: str = "agentverse"
    langchain_endpoint: str = "https://api.smith.langchain.com"

    # ── Auth / OAuth ─────────────────────────────────────────
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days

    google_client_id: Optional[str] = None
    google_client_secret: Optional[str] = None

    github_client_id: Optional[str] = None
    github_client_secret: Optional[str] = None

    frontend_url: str = "http://localhost:3000"

    # ── Tool APIs ────────────────────────────────────────────
    google_search_api_key: Optional[str] = None
    google_search_cx: Optional[str] = None
    serper_api_key: Optional[str] = None
    github_token: Optional[str] = None
    openweathermap_api_key: Optional[str] = None

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    email_from: str = "noreply@agentverse.ai"

    # ── File Storage ─────────────────────────────────────────
    upload_dir: str = "./uploads"
    max_file_size_mb: int = 50

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    # ── Agent Defaults ───────────────────────────────────────
    agent_max_iterations: int = 10
    agent_timeout_seconds: int = 300
    agent_max_retries: int = 3

    # ── Workflow ─────────────────────────────────────────────
    workflow_checkpoint_ttl_seconds: int = 3600

    # ── Memory ───────────────────────────────────────────────
    short_term_memory_ttl_seconds: int = 3600
    semantic_memory_top_k: int = 5


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance. Import this everywhere."""
    return Settings()


settings = get_settings()
