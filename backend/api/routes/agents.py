"""
AgentVerse — Agents API Routes
"""
from __future__ import annotations

from typing import Annotated, Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.dependencies import get_current_user, get_current_admin_user
from database.postgres import get_db_session
from models.agent import AgentRead, AgentORM, AgentType
from models.user import UserORM

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/", response_model=List[AgentRead])
async def list_agents(
    current_user: Annotated[UserORM, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Any:
    """List all registered agents in the system."""
    stmt = select(AgentORM)
    result = await db.execute(stmt)
    agents = result.scalars().all()
    
    # If DB is empty, return the hardcoded default agent types
    if not agents:
        from agents import list_agent_types, get_agent_class
        default_agents = []
        for t in list_agent_types():
            cls = get_agent_class(t)
            agent = AgentRead(
                id=uuid.uuid4(),  # Mock ID for now
                name=f"{t.title()} Agent",
                agent_type=t,
                llm_provider="openai",
                llm_model="gpt-4o",
                system_prompt=cls.system_prompt,
                capabilities=cls.capabilities,
                available_tools=cls.default_tools,
                config={},
                is_active=True,
                created_at=datetime.now(timezone.utc)
            )
            default_agents.append(agent)
        return default_agents
        
    return agents


@router.get("/{agent_type}", response_model=AgentRead)
async def get_agent(
    agent_type: str,
    current_user: Annotated[UserORM, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Any:
    """Get details for a specific agent type."""
    stmt = select(AgentORM).where(AgentORM.agent_type == agent_type)
    result = await db.execute(stmt)
    agent = result.scalar_one_or_none()
    
    if not agent:
        # Fallback to class definitions
        try:
            from agents import get_agent_class
            cls = get_agent_class(agent_type)
            import uuid
            from datetime import datetime, timezone
            return AgentRead(
                id=uuid.uuid4(),
                name=f"{agent_type.title()} Agent",
                agent_type=agent_type,
                llm_provider="openai",
                llm_model="gpt-4o",
                system_prompt=cls.system_prompt,
                capabilities=cls.capabilities,
                available_tools=cls.default_tools,
                config={},
                is_active=True,
                created_at=datetime.now(timezone.utc)
            )
        except Exception:
            raise HTTPException(status_code=404, detail=f"Agent type {agent_type} not found")
            
    return agent
