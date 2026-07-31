from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.models.task import TaskPriority
from app.schemas.user import UserResponse
from app.schemas.label import LabelResponse
from app.schemas.subtask import SubtaskResponse
from app.schemas.comment import CommentResponse
from app.schemas.attachment import AttachmentResponse

class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    start_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    order: float = 0.0

class TaskCreate(TaskBase):
    column_id: UUID
    assignee_ids: Optional[List[UUID]] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    column_id: Optional[UUID] = None
    start_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    order: Optional[float] = None
    assignee_ids: Optional[List[UUID]] = None

class TaskResponse(TaskBase):
    id: UUID
    project_id: UUID
    column_id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    assignees: List[UserResponse] = []
    labels: List[LabelResponse] = []
    subtasks: List[SubtaskResponse] = []
    comments: List[CommentResponse] = []
    attachments: List[AttachmentResponse] = []

    model_config = ConfigDict(from_attributes=True)
