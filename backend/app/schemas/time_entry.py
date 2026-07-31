from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.schemas.user import UserResponse

class TimeEntryManualCreate(BaseModel):
    started_at: datetime
    ended_at: datetime
    note: Optional[str] = None

class TimeEntryResponse(BaseModel):
    id: UUID
    task_id: UUID
    user_id: UUID
    started_at: datetime
    ended_at: Optional[datetime] = None
    duration_seconds: Optional[int] = 0
    note: Optional[str] = None
    created_at: datetime
    user: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)

class UserTimeReport(BaseModel):
    user: UserResponse
    total_duration_seconds: int

class ProjectTimeReport(BaseModel):
    project_id: UUID
    total_duration_seconds: int
    user_reports: List[UserTimeReport]
