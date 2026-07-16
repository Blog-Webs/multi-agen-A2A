"""
AgentVerse — Conversation Memory (PostgreSQL)
Stores persistent, chronological conversation history and summaries.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from database.postgres import get_db_session
from models.memory import ConversationMemoryORM, MemoryEntry, MemoryType


class ConversationMemoryService:
    """Manages persistent conversation history in PostgreSQL."""

    @staticmethod
    async def add(
        session_id: str,
        role: str,
        content: str,
        agent_type: str | None = None,
        summary: str | None = None,
        metadata: Dict[str, Any] | None = None
    ) -> MemoryEntry:
        async with get_db_session() as session:
            record = ConversationMemoryORM(
                session_id=session_id,
                role=role,
                content=content,
                agent_type=agent_type,
                summary=summary,
                metadata=metadata or {}
            )
            session.add(record)
            await session.commit()
            await session.refresh(record)

            return MemoryEntry(
                id=str(record.id),
                session_id=record.session_id,
                agent_type=record.agent_type,
                content=record.content,
                metadata={"role": record.role, **record.metadata},
                memory_type=MemoryType.CONVERSATION,
                created_at=record.created_at
            )

    @staticmethod
    async def get_history(session_id: str, limit: int = 50) -> List[MemoryEntry]:
        async with get_db_session() as session:
            stmt = select(ConversationMemoryORM).where(
                ConversationMemoryORM.session_id == session_id
            ).order_by(desc(ConversationMemoryORM.created_at)).limit(limit)
            
            result = await session.execute(stmt)
            records = result.scalars().all()
            
            return [
                MemoryEntry(
                    id=str(r.id),
                    session_id=r.session_id,
                    agent_type=r.agent_type,
                    content=r.content,
                    metadata={"role": r.role, **r.metadata},
                    memory_type=MemoryType.CONVERSATION,
                    created_at=r.created_at
                )
                for r in reversed(records)  # Return in chronological order
            ]

    @staticmethod
    async def get_formatted_history(session_id: str, limit: int = 10) -> List[Dict[str, str]]:
        entries = await ConversationMemoryService.get_history(session_id, limit)
        return [{"role": e.metadata.get("role", "user"), "content": e.content} for e in entries]
