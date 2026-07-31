from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class LabelBase(BaseModel):
    name: str
    color: str = "#6366F1"

class LabelCreate(LabelBase):
    pass

class LabelResponse(LabelBase):
    id: UUID
    project_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
