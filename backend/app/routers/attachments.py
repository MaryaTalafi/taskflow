import os
import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import settings
from app.core.permissions import get_current_user
from app.models.user import User
from app.models.task import Task
from app.models.attachment import Attachment
from app.schemas.attachment import AttachmentResponse
from app.services.activity_service import log_activity

router = APIRouter(tags=["Attachments"])

@router.post("/tasks/{id}/attachments", response_model=AttachmentResponse, status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    id: UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt_task = select(Task).where(Task.id == id)
    res_t = await db.execute(stmt_task)
    task = res_t.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    # Ensure uploads directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    file_extension = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    file_url = f"/uploads/{unique_filename}"

    attachment = Attachment(
        task_id=id,
        file_url=file_url,
        file_name=file.filename,
        uploaded_by=current_user.id
    )
    db.add(attachment)
    await db.flush()

    await log_activity(
        db=db,
        project_id=task.project_id,
        user_id=current_user.id,
        task_id=task.id,
        action_type="attachment_uploaded",
        description=f"uploaded attachment '{file.filename}' to task '{task.title}'"
    )

    await db.commit()

    stmt = select(Attachment).options(selectinload(Attachment.uploader)).where(Attachment.id == attachment.id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.get("/tasks/{id}/attachments", response_model=List[AttachmentResponse])
async def list_task_attachments(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Attachment)
        .options(selectinload(Attachment.uploader))
        .where(Attachment.task_id == id)
        .order_by(Attachment.created_at.desc())
    )
    res = await db.execute(stmt)
    return res.scalars().all()

@router.delete("/attachments/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attachment(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Attachment).where(Attachment.id == id)
    res = await db.execute(stmt)
    attachment = res.scalar_one_or_none()
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")

    # Remove physical file if exists
    filename = os.path.basename(attachment.file_url)
    filepath = os.path.join(settings.UPLOAD_DIR, filename)
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
        except Exception:
            pass

    await db.delete(attachment)
    await db.commit()
    return None
