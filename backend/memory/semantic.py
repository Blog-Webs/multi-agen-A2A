"""
AgentVerse — Semantic Memory (Qdrant)
Stores and retrieves high-dimensional vector embeddings for long-term knowledge.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from database.qdrant import upsert_vectors, search_vectors, ensure_collection
from models.memory import MemoryEntry, MemoryType, MemorySearchResult
from providers.factory import get_embedding_provider
from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)


class SemanticMemoryService:
    """Manages semantic (vector) memory using Qdrant and OpenAI embeddings."""

    @staticmethod
    async def initialize():
        await ensure_collection()

    @staticmethod
    async def add(
        session_id: str,
        content: str,
        agent_type: str | None = None,
        metadata: Dict[str, Any] | None = None,
        collection_name: str | None = None
    ) -> MemoryEntry:
        
        provider = get_embedding_provider()
        embedding = await provider.embed(content)
        
        entry = MemoryEntry(
            session_id=session_id,
            agent_type=agent_type,
            content=content,
            embedding=embedding,
            metadata=metadata or {},
            memory_type=MemoryType.SEMANTIC
        )
        
        payload = entry.model_dump(exclude={"embedding"})
        payload["session_id"] = session_id
        
        await upsert_vectors(
            vectors=[embedding],
            payloads=[payload],
            ids=[entry.id],
            collection_name=collection_name
        )
        
        log.info("Added semantic memory", memory_id=entry.id, session_id=session_id)
        return entry

    @staticmethod
    async def search(
        query: str,
        session_id: str | None = None,
        limit: int = 5,
        collection_name: str | None = None
    ) -> List[MemorySearchResult]:
        
        provider = get_embedding_provider()
        query_vector = await provider.embed(query)
        
        filter_conditions = {}
        if session_id:
            filter_conditions["session_id"] = session_id
            
        results = await search_vectors(
            query_vector=query_vector,
            top_k=limit,
            filter_conditions=filter_conditions if filter_conditions else None,
            collection_name=collection_name
        )
        
        return [
            MemorySearchResult(
                entry=MemoryEntry(**r["payload"]),
                score=r["score"],
                memory_type=MemoryType.SEMANTIC
            )
            for r in results
        ]
