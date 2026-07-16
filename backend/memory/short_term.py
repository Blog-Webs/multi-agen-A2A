"""
AgentVerse — Short-Term Memory (Redis)
Used for fast key-value storage of temporary agent context and workflow state.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from database.redis import RedisMemoryStore
from models.memory import MemoryEntry, MemoryType
from core.config import settings

_store = RedisMemoryStore(prefix="agentverse:memory:short_term")

class ShortTermMemoryService:
    """Manages short-term memory operations using Redis."""

    @staticmethod
    async def add(session_id: str, content: str, metadata: Dict[str, Any] | None = None) -> MemoryEntry:
        entry = MemoryEntry(
            session_id=session_id,
            content=content,
            metadata=metadata or {},
            memory_type=MemoryType.SHORT_TERM
        )
        
        # We append to a list in Redis for this session
        key = f"session:{session_id}"
        await _store.lpush(key, entry.model_dump())
        await _store.expire(key, settings.short_term_memory_ttl_seconds)
        
        return entry

    @staticmethod
    async def get_all(session_id: str, limit: int = 10) -> list[MemoryEntry]:
        key = f"session:{session_id}"
        raw_items = await _store.lrange(key, 0, limit - 1)
        return [MemoryEntry(**item) for item in raw_items]

    @staticmethod
    async def clear(session_id: str) -> None:
        key = f"session:{session_id}"
        await _store.delete(key)
