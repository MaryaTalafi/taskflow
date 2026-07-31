from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import get_current_user, require_project_role
from app.models.user import User
from app.models.workspace import WorkspaceRole
from app.models.project import ProjectMember
from app.models.label import Label, TaskLabel
from app.models.task import Task
from app.schemas.label import LabelCreate, LabelResponse

router = APIRouter(tags=["Labels"])

@router.post("/projects/{id}/labels", response_model=LabelResponse, status_code=status.HTTP_201_CREATED)
async def create_label(
    id: UUID,
    lbl_in: LabelCreate,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    db: AsyncSession = Depends(get_db)
):
    label = Label(
        project_id=id,
        name=lbl_in.name,
        color=lbl_in.color
    )
    db.add(label)
    await db.commit()
    await db.refresh(label)
    return label

@router.get("/projects/{id}/labels", response_model=List[LabelResponse])
async def list_project_labels(
    id: UUID,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Label).where(Label.project_id == id)
    res = await db.execute(stmt)
    return res.scalars().all()

@router.delete("/labels/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_label(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Label).where(Label.id == id)
    res = await db.execute(stmt)
    label = res.scalar_one_or_none()
    if not label:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label not found")

    await db.delete(label)
    await db.commit()
    return None

@router.post("/tasks/{id}/labels/{label_id}", status_code=status.HTTP_201_CREATED)
async def add_label_to_task(
    id: UUID,
    label_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt_task = select(Task).where(Task.id == id)
    res_t = await db.execute(stmt_task)
    if not res_t.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    stmt_lbl = select(Label).where(Label.id == label_id)
    res_l = await db.execute(stmt_lbl)
    if not res_l.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label not found")

    # Check existing association
    stmt_exist = select(TaskLabel).where(TaskLabel.task_id == id, TaskLabel.label_id == label_id)
    res_exist = await db.execute(stmt_exist)
    if res_exist.scalar_one_or_none():
        return {"message": "Label already associated"}

    task_label = TaskLabel(task_id=id, label_id=label_id)
    db.add(task_label)
    await db.commit()
    return {"message": "Label added to task"}

@router.delete("/tasks/{id}/labels/{label_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_label_from_task(
    id: UUID,
    label_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(TaskLabel).where(TaskLabel.task_id == id, TaskLabel.label_id == label_id)
    res = await db.execute(stmt)
    tl = res.scalar_one_or_none()
    if not tl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label association not found")

    await db.delete(tl)
    await db.commit()
    return None
