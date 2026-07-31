import re
from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import get_current_user
from app.models.user import User
from app.models.task import Task, TaskAssignee
from app.models.comment import Comment
from app.schemas.comment import CommentCreate, CommentResponse
from app.services.activity_service import log_activity
from app.services.notification_service import create_notification

router = APIRouter(tags=["Comments"])

@router.post("/tasks/{id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    id: UUID,
    comment_in: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt_task = select(Task).options(selectinload(Task.assignees)).where(Task.id == id)
    res_task = await db.execute(stmt_task)
    task = res_task.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    comment = Comment(
        task_id=id,
        user_id=current_user.id,
        content=comment_in.content
    )
    db.add(comment)
    await db.flush()

    await log_activity(
        db=db,
        project_id=task.project_id,
        user_id=current_user.id,
        task_id=task.id,
        action_type="comment_added",
        description=f"commented on task '{task.title}'"
    )

    # Notify assignees
    notified_users = set()
    for ta in task.assignees:
        if ta.user_id != current_user.id:
            notified_users.add(ta.user_id)
            await create_notification(
                db=db,
                user_id=ta.user_id,
                type="comment_added",
                content=f"{current_user.full_name} commented on task '{task.title}'",
                link=f"/projects/{task.project_id}?task={task.id}"
            )

    # Check @mentions (e.g. @email or @name)
    mentions = re.findall(r'@([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', comment_in.content)
    for email in mentions:
        stmt_u = select(User).where(User.email == email.lower())
        res_u = await db.execute(stmt_u)
        mentioned_user = res_u.scalar_one_or_none()
        if mentioned_user and mentioned_user.id != current_user.id and mentioned_user.id not in notified_users:
            notified_users.add(mentioned_user.id)
            await create_notification(
                db=db,
                user_id=mentioned_user.id,
                type="comment_mention",
                content=f"{current_user.full_name} mentioned you in a comment on task '{task.title}'",
                link=f"/projects/{task.project_id}?task={task.id}"
            )

    await db.commit()

    stmt = select(Comment).options(selectinload(Comment.user)).where(Comment.id == comment.id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.get("/tasks/{id}/comments", response_model=List[CommentResponse])
async def list_task_comments(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Comment)
        .options(selectinload(Comment.user))
        .where(Comment.task_id == id)
        .order_by(Comment.created_at.asc())
    )
    res = await db.execute(stmt)
    return res.scalars().all()

@router.delete("/comments/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Comment).where(Comment.id == id)
    res = await db.execute(stmt)
    comment = res.scalar_one_or_none()
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")

    if comment.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot delete other user's comment")

    await db.delete(comment)
    await db.commit()
    return None
