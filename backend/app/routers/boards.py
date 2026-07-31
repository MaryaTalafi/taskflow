from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import require_project_role
from app.models.workspace import WorkspaceRole
from app.models.project import Project, ProjectMember
from app.models.board import Board, Column
from app.models.task import Task, TaskAssignee
from app.models.label import TaskLabel, Label
from app.models.subtask import Subtask
from app.models.comment import Comment
from app.models.attachment import Attachment
from app.schemas.board import BoardResponse, ColumnCreate, ColumnUpdate, ColumnResponse
from app.schemas.task import TaskResponse
from app.schemas.user import UserResponse
from app.schemas.label import LabelResponse

router = APIRouter(tags=["Board"])

def build_task_response(task: Task) -> TaskResponse:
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

@router.get("/projects/{id}/board", response_model=BoardResponse)
async def get_project_board(
    id: UUID,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Board)
        .options(
            selectinload(Board.columns).options(
                selectinload(Column.tasks).options(
                    selectinload(Task.assignees).selectinload(TaskAssignee.user),
                    selectinload(Task.task_labels).selectinload(TaskLabel.label),
                    selectinload(Task.subtasks).selectinload(Subtask.assignee),
                    selectinload(Task.comments).selectinload(Comment.user),
                    selectinload(Task.attachments).selectinload(Attachment.uploader)
                )
            )
        )
        .where(Board.project_id == id)
    )
    res = await db.execute(stmt)
    board = res.scalar_one_or_none()

    if not board:
        # Create board if not existing
        board = Board(project_id=id)
        db.add(board)
        await db.commit()
        res = await db.execute(stmt)
        board = res.scalar_one()

    board_resp = BoardResponse.model_validate(board)

    # Map column task responses with loaded relationships
    for c_index, col in enumerate(board.columns):
        col_tasks = []
        for t in col.tasks:
            col_tasks.append(build_task_response(t))
        board_resp.columns[c_index].tasks = col_tasks

    return board_resp

@router.post("/projects/{id}/columns", response_model=ColumnResponse, status_code=status.HTTP_201_CREATED)
async def create_column(
    id: UUID,
    col_in: ColumnCreate,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.PROJECT_MANAGER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Board).where(Board.project_id == id)
    res = await db.execute(stmt)
    board = res.scalar_one_or_none()
    if not board:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Board not found")

    column = Column(
        board_id=board.id,
        name=col_in.name,
        order=col_in.order
    )
    db.add(column)
    await db.commit()

    stmt = select(Column).options(selectinload(Column.tasks)).where(Column.id == column.id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.patch("/columns/{id}", response_model=ColumnResponse)
async def update_column(
    id: UUID,
    col_in: ColumnUpdate,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Column).options(selectinload(Column.board)).where(Column.id == id)
    res = await db.execute(stmt)
    column = res.scalar_one_or_none()
    if not column:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Column not found")

    if col_in.name is not None:
        column.name = col_in.name
    if col_in.order is not None:
        column.order = col_in.order

    await db.commit()

    stmt = select(Column).options(selectinload(Column.tasks)).where(Column.id == id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.delete("/columns/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_column(
    id: UUID,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Column).where(Column.id == id)
    res = await db.execute(stmt)
    column = res.scalar_one_or_none()
    if not column:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Column not found")

    await db.delete(column)
    await db.commit()
    return None
