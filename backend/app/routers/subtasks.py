from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import get_current_user
from app.models.user import User
from app.models.task import Task
from app.models.subtask import Subtask
from app.schemas.subtask import SubtaskCreate, SubtaskUpdate, SubtaskResponse

router = APIRouter(tags=["Subtasks"])

@router.post("/tasks/{id}/subtasks", response_model=SubtaskResponse, status_code=status.HTTP_201_CREATED)
async def create_subtask(
    id: UUID,
    sub_in: SubtaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt_task = select(Task).where(Task.id == id)
    res_task = await db.execute(stmt_task)
    task = res_task.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    subtask = Subtask(
        task_id=id,
        title=sub_in.title,
        is_done=sub_in.is_done,
        order=sub_in.order,
        assignee_id=sub_in.assignee_id
    )
    db.add(subtask)
    await db.commit()

    stmt = select(Subtask).options(selectinload(Subtask.assignee)).where(Subtask.id == subtask.id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.patch("/subtasks/{id}", response_model=SubtaskResponse)
async def update_subtask(
    id: UUID,
    sub_in: SubtaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Subtask).where(Subtask.id == id)
    res = await db.execute(stmt)
    subtask = res.scalar_one_or_none()
    if not subtask:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subtask not found")

    for field, val in sub_in.model_dump(exclude_unset=True).items():
        setattr(subtask, field, val)

    await db.commit()

    stmt = select(Subtask).options(selectinload(Subtask.assignee)).where(Subtask.id == id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.delete("/subtasks/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subtask(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Subtask).where(Subtask.id == id)
    res = await db.execute(stmt)
    subtask = res.scalar_one_or_none()
    if not subtask:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subtask not found")

    await db.delete(subtask)
    await db.commit()
    return None
