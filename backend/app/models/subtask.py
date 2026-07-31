import uuid
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Boolean, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.base import GUID, TimestampMixin

if TYPE_CHECKING:
    from app.models.task import Task
    from app.models.user import User

class Subtask(Base, TimestampMixin):
    __tablename__ = "subtasks"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    order: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    task: Mapped["Task"] = relationship("Task", back_populates="subtasks")
    assignee: Mapped[Optional["User"]] = relationship("User")
