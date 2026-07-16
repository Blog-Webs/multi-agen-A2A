"""
AgentVerse — Workflows API Routes
"""
from __future__ import annotations

import uuid
from typing import Annotated, Any, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_user
from database.postgres import get_db_session
from models.user import UserORM
from models.workflow import WorkflowRead, WorkflowORM

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("/", response_model=List[WorkflowRead])
async def list_workflows(
    current_user: Annotated[UserORM, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    skip: int = 0,
    limit: int = 20,
) -> Any:
    """List workflows for the current user."""
    stmt = select(WorkflowORM).where(
        WorkflowORM.user_id == str(current_user.id)
    ).order_by(desc(WorkflowORM.created_at)).offset(skip).limit(limit)
    
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{workflow_id}", response_model=WorkflowRead)
async def get_workflow(
    workflow_id: uuid.UUID,
    current_user: Annotated[UserORM, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Any:
    """Get details for a specific workflow."""
    stmt = select(WorkflowORM).where(
        WorkflowORM.id == workflow_id,
        WorkflowORM.user_id == str(current_user.id)
    )
    result = await db.execute(stmt)
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
        
    return workflow
