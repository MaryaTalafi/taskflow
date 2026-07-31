from uuid import UUID
from datetime import datetime, timezone
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import get_current_user, require_project_role
from app.models.user import User
from app.models.workspace import WorkspaceRole
from app.models.project import ProjectMember
from app.models.task import Task
from app.models.time_entry import TimeEntry
from app.schemas.time_entry import (
    TimeEntryManualCreate,
    TimeEntryResponse,
    ProjectTimeReport,
    UserTimeReport,
)
from app.schemas.user import UserResponse

router = APIRouter(tags=["Time Tracking"])

def now_utc():
    return datetime.now(timezone.utc)

@router.post("/tasks/{id}/time-entries/start", response_model=TimeEntryResponse, status_code=status.HTTP_201_CREATED)
async def start_timer(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt_task = select(Task).where(Task.id == id)
    res_t = await db.execute(stmt_task)
    task = res_t.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    # Check for active running timer for this user on this task
    stmt_active = select(TimeEntry).where(
        TimeEntry.task_id == id,
        TimeEntry.user_id == current_user.id,
        TimeEntry.ended_at.is_(None)
    )
    res_act = await db.execute(stmt_active)
    active_entry = res_act.scalar_one_or_none()
    if active_entry:
        stmt = select(TimeEntry).options(selectinload(TimeEntry.user)).where(TimeEntry.id == active_entry.id)
        res = await db.execute(stmt)
        return res.scalar_one()

    entry = TimeEntry(
        task_id=id,
        user_id=current_user.id,
        started_at=now_utc()
    )
    db.add(entry)
    await db.commit()

    stmt = select(TimeEntry).options(selectinload(TimeEntry.user)).where(TimeEntry.id == entry.id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.post("/tasks/{id}/time-entries/stop", response_model=TimeEntryResponse)
async def stop_timer(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt_active = select(TimeEntry).where(
        TimeEntry.task_id == id,
        TimeEntry.user_id == current_user.id,
        TimeEntry.ended_at.is_(None)
    )
    res_act = await db.execute(stmt_active)
    active_entry = res_act.scalar_one_or_none()
    if not active_entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active timer found for this task")

    stopped_time = now_utc()
    active_entry.ended_at = stopped_time

    # Ensure tz-awareness compatibility for subtraction
    start_t = active_entry.started_at
    if start_t.tzinfo is None:
        start_t = start_t.replace(tzinfo=timezone.utc)

    duration = int((stopped_time - start_t).total_seconds())
    active_entry.duration_seconds = max(0, duration)

    await db.commit()

    stmt = select(TimeEntry).options(selectinload(TimeEntry.user)).where(TimeEntry.id == active_entry.id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.post("/tasks/{id}/time-entries", response_model=TimeEntryResponse, status_code=status.HTTP_201_CREATED)
async def create_manual_time_entry(
    id: UUID,
    entry_in: TimeEntryManualCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt_task = select(Task).where(Task.id == id)
    res_t = await db.execute(stmt_task)
    task = res_t.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    start_t = entry_in.started_at
    end_t = entry_in.ended_at
    duration = int((end_t - start_t).total_seconds())
    if duration < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="End time must be after start time")

    entry = TimeEntry(
        task_id=id,
        user_id=current_user.id,
        started_at=start_t,
        ended_at=end_t,
        duration_seconds=duration,
        note=entry_in.note
    )
    db.add(entry)
    await db.commit()

    stmt = select(TimeEntry).options(selectinload(TimeEntry.user)).where(TimeEntry.id == entry.id)
    res = await db.execute(stmt)
    return res.scalar_one()

@router.get("/tasks/{id}/time-entries", response_model=List[TimeEntryResponse])
async def list_task_time_entries(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(TimeEntry)
        .options(selectinload(TimeEntry.user))
        .where(TimeEntry.task_id == id)
        .order_by(TimeEntry.started_at.desc())
    )
    res = await db.execute(stmt)
    return res.scalars().all()

@router.get("/projects/{id}/time-report", response_model=ProjectTimeReport)
async def get_project_time_report(
    id: UUID,
    _member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    db: AsyncSession = Depends(get_db)
):
    # Fetch all tasks for project
    stmt_tasks = select(Task.id).where(Task.project_id == id)
    res_t = await db.execute(stmt_tasks)
    task_ids = res_t.scalars().all()

    if not task_ids:
        return ProjectTimeReport(
            project_id=id,
            total_duration_seconds=0,
            user_reports=[]
        )

    stmt_entries = (
        select(TimeEntry)
        .options(selectinload(TimeEntry.user))
        .where(TimeEntry.task_id.in_(task_ids))
    )
    res_e = await db.execute(stmt_entries)
    entries = res_e.scalars().all()

    user_totals: Dict[UUID, int] = {}
    user_map: Dict[UUID, User] = {}

    total_proj_duration = 0

    for entry in entries:
        dur = entry.duration_seconds or 0
        total_proj_duration += dur
        uid = entry.user_id
        user_totals[uid] = user_totals.get(uid, 0) + dur
        if uid not in user_map and entry.user:
            user_map[uid] = entry.user

    user_reports = [
        UserTimeReport(
            user=UserResponse.model_validate(user_map[uid]),
            total_duration_seconds=dur
        )
        for uid, dur in user_totals.items() if uid in user_map
    ]

    return ProjectTimeReport(
        project_id=id,
        total_duration_seconds=total_proj_duration,
        user_reports=user_reports
    )
