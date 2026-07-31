from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.schemas.user import UserResponse

class SubtaskBase(BaseModel):
    title: str
    is_done: bool = False
    order: float = 0.0
    assignee_id: Optional[UUID] = None

class SubtaskCreate(SubtaskBase):
    pass

class SubtaskUpdate(BaseModel):
    title: Optional[str] = None
    is_done: Optional[bool] = None
    order: Optional[float] = None
    assignee_id: Optional[UUID] = None

class SubtaskResponse(SubtaskBase):
    id: UUID
    task_id: UUID
    created_at: datetime
    updated_at: datetime
    assignee: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)
