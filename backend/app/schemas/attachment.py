from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.schemas.user import UserResponse

class AttachmentResponse(BaseModel):
    id: UUID
    task_id: UUID
    file_url: str
    file_name: str
    uploaded_by: UUID
    created_at: datetime
    uploader: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)
