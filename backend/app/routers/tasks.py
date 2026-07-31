from uuid import UUID
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import get_current_user, require_project_role
from app.models.user import User
from app.models.workspace import WorkspaceRole
from app.models.project import Project, ProjectMember
from app.models.board import Column
from app.models.task import Task, TaskAssignee, TaskPriority
from app.models.label import TaskLabel, Label
from app.models.subtask import Subtask
from app.models.comment import Comment
from app.models.attachment import Attachment
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse
from app.schemas.user import UserResponse
from app.schemas.label import LabelResponse
from app.services.activity_service import log_activity
from app.services.notification_service import create_notification

router = APIRouter(tags=["Tasks"])

def build_task_dto(task: Task) -> TaskResponse:
    assignee_users = [ta.user for ta in task.assignees if ta.user]
    labels_list = [tl.label for tl in task.task_labels if tl.label]

    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        column_id=task.column_id,
        title=task.title,
        description=task.description,
        priority=task.priority,
        due_date=task.due_date,
        order=task.order,
        created_at=task.created_at,
        updated_at=task.updated_at,
        assignees=[UserResponse.model_validate(u) for u in assignee_users],
        labels=[LabelResponse.model_validate(lbl) for lbl in labels_list],
    )

async def fetch_full_task(db: AsyncSession, task_id: UUID) -> Task:
    stmt = (
        select(Task)
        .options(
            selectinload(Task.assignees).selectinload(TaskAssignee.user),
            selectinload(Task.task_labels).selectinload(TaskLabel.label),
            selectinload(Task.subtasks).selectinload(Subtask.assignee),
            selectinload(Task.comments).selectinload(Comment.user),
            selectinload(Task.attachments).selectinload(Attachment.uploader)
        )
        .where(Task.id == task_id)
    )
    res = await db.execute(stmt)
    task = res.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task

@router.post("/projects/{id}/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    id: UUID,
    task_in: TaskCreate,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check column exists
    stmt_col = select(Column).where(Column.id == task_in.column_id)
    res_col = await db.execute(stmt_col)
    col = res_col.scalar_one_or_none()
    if not col:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Column not found")

    task = Task(
        project_id=id,
        column_id=task_in.column_id,
        title=task_in.title,
        description=task_in.description,
        priority=task_in.priority,
        start_date=task_in.start_date,
        due_date=task_in.due_date,
        created_by=current_user.id,
        order=task_in.order
    )
    db.add(task)
    await db.flush()

    if task_in.assignee_ids:
        for uid in task_in.assignee_ids:
            ta = TaskAssignee(task_id=task.id, user_id=uid)
            db.add(ta)
            if uid != current_user.id:
                await create_notification(
                    db=db,
                    user_id=uid,
                    type="task_assigned",
                    content=f"You were assigned to task '{task.title}' by {current_user.full_name}",
                    link=f"/projects/{id}?task={task.id}"
                )

    await log_activity(
        db=db,
        project_id=id,
        user_id=current_user.id,
        task_id=task.id,
        action_type="task_created",
        description=f"created task '{task.title}'"
    )

    await db.commit()
    full_task = await fetch_full_task(db, task.id)
    return build_task_dto(full_task)

@router.get("/projects/{id}/tasks", response_model=List[TaskResponse])
async def list_project_tasks(
    id: UUID,
    assignee_id: Optional[UUID] = None,
    label_id: Optional[UUID] = None,
    priority: Optional[TaskPriority] = None,
    column_id: Optional[UUID] = None,
    due_after: Optional[datetime] = None,
    due_before: Optional[datetime] = None,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Task)
        .options(
            selectinload(Task.assignees).selectinload(TaskAssignee.user),
            selectinload(Task.task_labels).selectinload(TaskLabel.label),
            selectinload(Task.subtasks).selectinload(Subtask.assignee),
            selectinload(Task.comments).selectinload(Comment.user),
            selectinload(Task.attachments).selectinload(Attachment.uploader)
        )
        .where(Task.project_id == id)
    )

    if assignee_id:
        stmt = stmt.join(Task.assignees).where(TaskAssignee.user_id == assignee_id)
    if label_id:
        stmt = stmt.join(Task.task_labels).where(TaskLabel.label_id == label_id)
    if priority:
        stmt = stmt.where(Task.priority == priority)
    if column_id:
        stmt = stmt.where(Task.column_id == column_id)
    if due_after:
        stmt = stmt.where(Task.due_date >= due_after)
    if due_before:
        stmt = stmt.where(Task.due_date <= due_before)

    stmt = stmt.order_by(Task.order)
    res = await db.execute(stmt)
    tasks = res.scalars().unique().all()

    return [build_task_dto(t) for t in tasks]

@router.get("/tasks/me", response_model=List[TaskResponse])
async def get_my_tasks(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Task)
        .join(TaskAssignee, Task.id == TaskAssignee.task_id)
        .options(
            selectinload(Task.assignees).selectinload(TaskAssignee.user),
            selectinload(Task.task_labels).selectinload(TaskLabel.label),
            selectinload(Task.subtasks).selectinload(Subtask.assignee),
            selectinload(Task.comments).selectinload(Comment.user),
            selectinload(Task.attachments).selectinload(Attachment.uploader)
        )
        .where(TaskAssignee.user_id == current_user.id)
        .order_by(Task.due_date.asc().nullslast())
    )
    res = await db.execute(stmt)
    tasks = res.scalars().unique().all()
    return [build_task_dto(t) for t in tasks]

@router.get("/tasks/{id}", response_model=TaskResponse)
async def get_task(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    task = await fetch_full_task(db, id)
    return build_task_dto(task)

@router.patch("/tasks/{id}", response_model=TaskResponse)
async def update_task(
    id: UUID,
    task_in: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    task = await fetch_full_task(db, id)
    old_column_id = task.column_id

    # Apply scalar updates
    update_data = task_in.model_dump(exclude_unset=True, exclude={"assignee_ids"})
    for field, val in update_data.items():
        setattr(task, field, val)

    # Handle assignee updates if passed
    if task_in.assignee_ids is not None:
        # Delete existing assignees
        stmt_del = select(TaskAssignee).where(TaskAssignee.task_id == id)
        res_del = await db.execute(stmt_del)
        for old_ta in res_del.scalars().all():
            await db.delete(old_ta)

        # Add new assignees
        for uid in task_in.assignee_ids:
            ta = TaskAssignee(task_id=id, user_id=uid)
            db.add(ta)
            if uid != current_user.id:
                await create_notification(
                    db=db,
                    user_id=uid,
                    type="task_assigned",
                    content=f"You were assigned to task '{task.title}' by {current_user.full_name}",
                    link=f"/projects/{task.project_id}?task={task.id}"
                )

    # Log specific activities
    if task_in.column_id and task_in.column_id != old_column_id:
        stmt_new_col = select(Column).where(Column.id == task_in.column_id)
        res_col = await db.execute(stmt_new_col)
        new_col = res_col.scalar_one_or_none()
        col_name = new_col.name if new_col else "new column"
        await log_activity(
            db=db,
            project_id=task.project_id,
            user_id=current_user.id,
            task_id=task.id,
            action_type="task_status_changed",
            description=f"moved task '{task.title}' to {col_name}"
        )
    else:
        await log_activity(
            db=db,
            project_id=task.project_id,
            user_id=current_user.id,
            task_id=task.id,
            action_type="task_updated",
            description=f"updated task '{task.title}'"
        )

    await db.commit()
    full_task = await fetch_full_task(db, id)
    return build_task_dto(full_task)

@router.delete("/tasks/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Task).where(Task.id == id)
    res = await db.execute(stmt)
    task = res.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    proj_id = task.project_id
    task_title = task.title

    await db.delete(task)

    await log_activity(
        db=db,
        project_id=proj_id,
        user_id=current_user.id,
        action_type="task_deleted",
        description=f"deleted task '{task_title}'"
    )

    await db.commit()
    return None
