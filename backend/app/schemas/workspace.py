from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.models.workspace import WorkspaceRole
from app.schemas.user import UserResponse

class WorkspaceBase(BaseModel):
    name: str
    description: Optional[str] = None

class WorkspaceCreate(WorkspaceBase):
    pass

class WorkspaceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class WorkspaceMemberAdd(BaseModel):
    email: str
    role: WorkspaceRole = WorkspaceRole.MEMBER

class WorkspaceMemberUpdateRole(BaseModel):
    role: WorkspaceRole

class WorkspaceMemberResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    user_id: UUID
    role: WorkspaceRole
    created_at: datetime
    user: UserResponse

    model_config = ConfigDict(from_attributes=True)

class WorkspaceResponse(WorkspaceBase):
    id: UUID
    owner_id: UUID
    created_at: datetime
    updated_at: datetime
    owner: Optional[UserResponse] = None
    members: Optional[List[WorkspaceMemberResponse]] = None

    model_config = ConfigDict(from_attributes=True)
