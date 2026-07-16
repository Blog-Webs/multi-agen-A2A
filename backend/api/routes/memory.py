"""
AgentVerse — Memory API Routes
"""
from __future__ import annotations

from typing import Annotated, Any, Dict

from fastapi import APIRouter, Depends

from api.dependencies import get_current_user
from memory.semantic import SemanticMemoryService
from memory.conversation import ConversationMemoryService
from models.user import UserORM

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("/conversation/{session_id}")
async def get_conversation_history(
    session_id: str,
    current_user: Annotated[UserORM, Depends(get_current_user)],
) -> Any:
    """Get the full conversation history for a session."""
    entries = await ConversationMemoryService.get_history(session_id)
    return entries


@router.post("/search")
async def search_memory(
    request: Dict[str, Any],
    current_user: Annotated[UserORM, Depends(get_current_user)],
) -> Any:
    """Semantic search across vector memory."""
    query = request.get("query", "")
    session_id = request.get("session_id")
    limit = int(request.get("limit", 5))
    
    results = await SemanticMemoryService.search(
        query=query,
        session_id=session_id,
        limit=limit
    )
    return results
