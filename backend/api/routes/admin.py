"""
AgentVerse — Admin API Routes
"""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_admin_user
from database.postgres import get_db_session
from models.user import UserORM
from models.workflow import WorkflowORM

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
async def get_platform_stats(
    current_user: Annotated[UserORM, Depends(get_current_admin_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Any:
    """Get high-level platform statistics for the admin dashboard."""
    
    # Total Users
    users_result = await db.execute(select(func.count(UserORM.id)))
    total_users = users_result.scalar() or 0
    
    # Total Workflows
    workflows_result = await db.execute(select(func.count(WorkflowORM.id)))
    total_workflows = workflows_result.scalar() or 0
    
    return {
        "total_users": total_users,
        "total_workflows": total_workflows,
        "active_agents": 14,
        "status": "healthy"
    }
