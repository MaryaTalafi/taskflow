from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import (
    get_current_user,
    require_workspace_role,
    require_project_role,
    get_workspace_member_record,
    get_project_member_record,
)
from app.models.user import User
from app.models.workspace import WorkspaceRole
from app.models.project import Project, ProjectMember, ProjectStatus
from app.models.board import Board, Column
from app.models.task import Task
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectMemberAdd,
    ProjectMemberResponse,
)

router = APIRouter(tags=["Projects"])

async def calculate_project_stats(db: AsyncSession, project: Project) -> ProjectResponse:
    # Count total tasks and done tasks (tasks in column named 'Done' or last column)
    stmt_tasks = select(Task).where(Task.project_id == project.id)
    res_tasks = await db.execute(stmt_tasks)
    all_tasks = res_tasks.scalars().all()

    total_count = len(all_tasks)
    completed_count = 0

    if total_count > 0:
        # Check columns to identify done column
        stmt_done_col = (
            select(Column.id)
            .join(Board, Column.board_id == Board.id)
            .where(Board.project_id == project.id, func.lower(Column.name) == "done")
        )
        res_done_col = await db.execute(stmt_done_col)
        done_col_ids = set(res_done_col.scalars().all())

        for task in all_tasks:
            if task.column_id in done_col_ids:
                completed_count += 1

    progress = round((completed_count / total_count * 100.0), 1) if total_count > 0 else 0.0

    resp = ProjectResponse.model_validate(project)
    resp.task_count = total_count
    resp.completed_task_count = completed_count
    resp.progress_percentage = progress
    return resp

@router.post("/workspaces/{ws_id}/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    ws_id: UUID,
    proj_in: ProjectCreate,
    _member: WorkspaceRole = Depends(require_workspace_role(WorkspaceRole.PROJECT_MANAGER, param_name="ws_id")),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    project = Project(
        workspace_id=ws_id,
        name=proj_in.name,
        description=proj_in.description,
        color=proj_in.color or "#4F46E5",
        start_date=proj_in.start_date,
        end_date=proj_in.end_date,
        status=proj_in.status,
        created_by=current_user.id
    )
    db.add(project)
    await db.flush()

    # Add creator as project member with ADMIN role
    proj_member = ProjectMember(
        project_id=project.id,
        user_id=current_user.id,
        role=WorkspaceRole.ADMIN
    )
    db.add(proj_member)

    # Create default Board and standard Columns
    board = Board(project_id=project.id)
    db.add(board)
    await db.flush()

    cols = [
        Column(board_id=board.id, name="To Do", order=1.0),
        Column(board_id=board.id, name="In Progress", order=2.0),
        Column(board_id=board.id, name="In Review", order=3.0),
        Column(board_id=board.id, name="Done", order=4.0),
    ]
    db.add_all(cols)
    await db.commit()

    stmt = (
        select(Project)
        .options(selectinload(Project.members).selectinload(ProjectMember.user))
        .where(Project.id == project.id)
    )
    res = await db.execute(stmt)
    proj_obj = res.scalar_one()
    return await calculate_project_stats(db, proj_obj)

@router.get("/workspaces/{ws_id}/projects", response_model=List[ProjectResponse])
async def list_workspace_projects(
    ws_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Ensure workspace member
    ws_member = await get_workspace_member_record(db, ws_id, current_user.id)
    if not ws_member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this workspace")

    stmt = (
        select(Project)
        .options(selectinload(Project.members).selectinload(ProjectMember.user))
        .where(Project.workspace_id == ws_id)
    )
    res = await db.execute(stmt)
    projects = res.scalars().all()

    output = []
    for proj in projects:
        # Filter if user is regular member and not assigned to project (unless workspace admin)
        if ws_member.role != WorkspaceRole.ADMIN:
            is_proj_member = any(pm.user_id == current_user.id for pm in proj.members)
            if not is_proj_member:
                continue
        output.append(await calculate_project_stats(db, proj))

    return output

@router.get("/projects/{id}", response_model=ProjectResponse)
async def get_project(
    id: UUID,
    _proj_member: ProjectMember = Depends(require_project_role(WorkspaceRole.MEMBER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Project)
        .options(selectinload(Project.members).selectinload(ProjectMember.user))
        .where(Project.id == id)
    )
    res = await db.execute(stmt)
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    return await calculate_project_stats(db, project)

@router.patch("/projects/{id}", response_model=ProjectResponse)
async def update_project(
    id: UUID,
    proj_in: ProjectUpdate,
    _proj_member: ProjectMember = Depends(require_project_role(WorkspaceRole.PROJECT_MANAGER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Project).where(Project.id == id)
    res = await db.execute(stmt)
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    for field, val in proj_in.model_dump(exclude_unset=True).items():
        setattr(project, field, val)

    await db.commit()

    stmt = (
        select(Project)
        .options(selectinload(Project.members).selectinload(ProjectMember.user))
        .where(Project.id == id)
    )
    res = await db.execute(stmt)
    return await calculate_project_stats(db, res.scalar_one())

@router.delete("/projects/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    id: UUID,
    _proj_member: ProjectMember = Depends(require_project_role(WorkspaceRole.PROJECT_MANAGER)),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Project).where(Project.id == id)
    res = await db.execute(stmt)
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    await db.delete(project)
    await db.commit()
    return None

@router.post("/projects/{id}/members", response_model=ProjectMemberResponse, status_code=status.HTTP_201_CREATED)
async def add_project_member(
    id: UUID,
    member_in: ProjectMemberAdd,
    _admin: ProjectMember = Depends(require_project_role(WorkspaceRole.PROJECT_MANAGER)),
    db: AsyncSession = Depends(get_db)
):
    # Verify user exists
    stmt_user = select(User).where(User.id == member_in.user_id)
    res_user = await db.execute(stmt_user)
    target_user = res_user.scalar_one_or_none()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    existing = await get_project_member_record(db, id, member_in.user_id)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is already a member of this project")

    new_member = ProjectMember(
        project_id=id,
        user_id=member_in.user_id,
        role=member_in.role
    )
    db.add(new_member)
    await db.commit()

    stmt = (
        select(ProjectMember)
        .options(selectinload(ProjectMember.user))
        .where(ProjectMember.id == new_member.id)
    )
    res = await db.execute(stmt)
    return res.scalar_one()

@router.delete("/projects/{id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_project_member(
    id: UUID,
    user_id: UUID,
    _admin: ProjectMember = Depends(require_project_role(WorkspaceRole.PROJECT_MANAGER)),
    db: AsyncSession = Depends(get_db)
):
    existing = await get_project_member_record(db, id, user_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project member not found")

    await db.delete(existing)
    await db.commit()
    return None
