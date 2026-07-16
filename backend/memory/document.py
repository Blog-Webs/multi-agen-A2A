"""
AgentVerse — Document Memory (MongoDB)
Stores large unstructured documents, artifacts, and generated outputs.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

from database.mongodb import MongoCollection
from models.memory import MemoryEntry, MemoryType


class DocumentMemoryService:
    """Manages document storage using MongoDB."""
    
    _collection = MongoCollection("documents")

    @staticmethod
    async def add(
        session_id: str,
        content: str,
        title: str | None = None,
        agent_type: str | None = None,
        metadata: Dict[str, Any] | None = None
    ) -> MemoryEntry:
        
        entry = MemoryEntry(
            session_id=session_id,
            agent_type=agent_type,
            content=content,
            metadata={"title": title, **(metadata or {})},
            memory_type=MemoryType.DOCUMENT
        )
        
        doc = entry.model_dump()
        doc["_id"] = doc.pop("id")
        
        await DocumentMemoryService._collection.insert_one(doc)
        return entry

    @staticmethod
    async def get(document_id: str) -> Optional[MemoryEntry]:
        doc = await DocumentMemoryService._collection.find_one({"_id": document_id})
        if not doc:
            return None
        doc["id"] = doc.pop("_id")
        return MemoryEntry(**doc)

    @staticmethod
    async def find_by_session(session_id: str, limit: int = 20) -> List[MemoryEntry]:
        docs = await DocumentMemoryService._collection.find_many(
            filter={"session_id": session_id},
            sort=[("created_at", -1)],
            limit=limit
        )
        
        results = []
        for doc in docs:
            doc["id"] = doc.pop("_id")
            results.append(MemoryEntry(**doc))
        return results
