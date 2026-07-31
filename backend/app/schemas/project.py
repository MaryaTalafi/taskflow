from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.models.project import ProjectStatus
from app.models.workspace import WorkspaceRole
from app.schemas.user import UserResponse

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    color: Optional[str] = "#4F46E5"
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: ProjectStatus = ProjectStatus.ACTIVE

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[ProjectStatus] = None

class ProjectMemberAdd(BaseModel):
    user_id: UUID
    role: WorkspaceRole = WorkspaceRole.MEMBER

class ProjectMemberResponse(BaseModel):
    id: UUID
    project_id: UUID
    user_id: UUID
    role: WorkspaceRole
    created_at: datetime
    user: UserResponse

    model_config = ConfigDict(from_attributes=True)

class ProjectResponse(ProjectBase):
    id: UUID
    workspace_id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    members: Optional[List[ProjectMemberResponse]] = None
    task_count: Optional[int] = 0
    completed_task_count: Optional[int] = 0
    progress_percentage: Optional[float] = 0.0

    model_config = ConfigDict(from_attributes=True)
