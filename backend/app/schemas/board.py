from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.schemas.task import TaskResponse

class ColumnBase(BaseModel):
    name: str
    order: float = 0.0

class ColumnCreate(ColumnBase):
    pass

class ColumnUpdate(BaseModel):
    name: Optional[str] = None
    order: Optional[float] = None

class ColumnResponse(ColumnBase):
    id: UUID
    board_id: UUID
    created_at: datetime
    updated_at: datetime
    tasks: List[TaskResponse] = []

    model_config = ConfigDict(from_attributes=True)

class BoardResponse(BaseModel):
    id: UUID
    project_id: UUID
    created_at: datetime
    updated_at: datetime
    columns: List[ColumnResponse] = []

    model_config = ConfigDict(from_attributes=True)
