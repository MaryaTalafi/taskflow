from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import get_current_user, require_project_role
from app.models.user import User
from app.models.workspace import WorkspaceRole
from app.models.project import ProjectMember
from app.models.activity import ActivityLog
from app.schemas.activity import ActivityLogResponse

router = APIRouter(tags=["Activity Feed"])

@router.get("/projects/{id}/activity", response_model=List[ActivityLogResponse])
async def get_project_activity(
    id: UUID,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(ActivityLog)
        .options(selectinload(ActivityLog.user))
        .where(ActivityLog.project_id == id)
        .order_by(ActivityLog.created_at.desc())
    )
    res = await db.execute(stmt)
    return res.scalars().all()

@router.get("/tasks/{id}/activity", response_model=List[ActivityLogResponse])
async def get_task_activity(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(ActivityLog)
        .options(selectinload(ActivityLog.user))
        .where(ActivityLog.task_id == id)
        .order_by(ActivityLog.created_at.desc())
    )
    res = await db.execute(stmt)
    return res.scalars().all()
