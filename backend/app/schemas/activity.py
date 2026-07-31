from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.schemas.user import UserResponse

class ActivityLogResponse(BaseModel):
    id: UUID
    project_id: UUID
    task_id: Optional[UUID] = None
    user_id: UUID
    action_type: str
    description: str
    created_at: datetime
    user: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)
