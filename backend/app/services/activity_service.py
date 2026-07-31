import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.activity import ActivityLog

async def log_activity(
    db: AsyncSession,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    action_type: str,
    description: str,
    task_id: Optional[uuid.UUID] = None
) -> ActivityLog:
    log_entry = ActivityLog(
        project_id=project_id,
        user_id=user_id,
        task_id=task_id,
        action_type=action_type,
        description=description
    )
    db.add(log_entry)
    await db.flush()
    return log_entry
