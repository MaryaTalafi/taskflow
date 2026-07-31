from uuid import UUID
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.permissions import (
    get_current_user,
    require_workspace_role,
    get_workspace_member_record,
)
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceUpdate,
    WorkspaceResponse,
    WorkspaceMemberAdd,
    WorkspaceMemberUpdateRole,
    WorkspaceMemberResponse,
)

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])

@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    ws_in: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    workspace = Workspace(
        name=ws_in.name,
        description=ws_in.description,
        owner_id=current_user.id
    )
    db.add(workspace)
    await db.flush()

    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=current_user.id,
        role=WorkspaceRole.ADMIN
    )
    db.add(member)
    await db.commit()

    # Query with relationships loaded
    stmt = (
        select(Workspace)
        .options(
            selectinload(Workspace.owner),
            selectinload(Workspace.members).selectinload(WorkspaceMember.user)
        )
        .where(Workspace.id == workspace.id)
    )
    res = await db.execute(stmt)
    return res.scalar_one()

@router.get("", response_model=List[WorkspaceResponse])
async def list_user_workspaces(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(Workspace)
        .join(WorkspaceMember, Workspace.id == WorkspaceMember.workspace_id)
        .options(
            selectinload(Workspace.owner),
            selectinload(Workspace.members).selectinload(WorkspaceMember.user)
        )
        .where(WorkspaceMember.user_id == current_user.id)
    )
    result = await db.execute(stmt)
    return result.scalars().all()

@router.get("/{id}", response_model=WorkspaceResponse)
async def get_workspace(
    id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    member = await get_workspace_member_record(db, id, current_user.id)
    if not member:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this workspace")

    stmt = (
        select(Workspace)
        .options(
            selectinload(Workspace.owner),
            selectinload(Workspace.members).selectinload(WorkspaceMember.user)
        )
        .where(Workspace.id == id)
    )
    res = await db.execute(stmt)
    workspace = res.scalar_one_or_none()
    if not workspace:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
    return workspace

@router.patch("/{id}", response_model=WorkspaceResponse)
async def update_workspace(
    id: UUID,
    ws_in: WorkspaceUpdate,
    _member: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Workspace).where(Workspace.id == id)
    res = await db.execute(stmt)
    workspace = res.scalar_one_or_none()
    if not workspace:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    if ws_in.name is not None:
        workspace.name = ws_in.name
    if ws_in.description is not None:
        workspace.description = ws_in.description

    await db.commit()

    stmt = (
        select(Workspace)
        .options(
            selectinload(Workspace.owner),
            selectinload(Workspace.members).selectinload(WorkspaceMember.user)
        )
        .where(Workspace.id == id)
    )
    res = await db.execute(stmt)
    return res.scalar_one()

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(
    id: UUID,
    _member: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(Workspace).where(Workspace.id == id)
    res = await db.execute(stmt)
    workspace = res.scalar_one_or_none()
    if not workspace:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    await db.delete(workspace)
    await db.commit()
    return None

@router.post("/{id}/members", response_model=WorkspaceMemberResponse, status_code=status.HTTP_201_CREATED)
async def add_workspace_member(
    id: UUID,
    member_in: WorkspaceMemberAdd,
    _admin: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    # Find target user by email
    stmt = select(User).where(User.email == member_in.email.lower())
    res = await db.execute(stmt)
    target_user = res.scalar_one_or_none()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User with provided email not found")

    # Check if already a member
    existing = await get_workspace_member_record(db, id, target_user.id)
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is already a member of this workspace")

    new_member = WorkspaceMember(
        workspace_id=id,
        user_id=target_user.id,
        role=member_in.role
    )
    db.add(new_member)
    await db.commit()

    stmt = (
        select(WorkspaceMember)
        .options(selectinload(WorkspaceMember.user))
        .where(WorkspaceMember.id == new_member.id)
    )
    res = await db.execute(stmt)
    return res.scalar_one()

@router.delete("/{id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_workspace_member(
    id: UUID,
    user_id: UUID,
    _admin: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    existing = await get_workspace_member_record(db, id, user_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace member not found")

    await db.delete(existing)
    await db.commit()
    return None

@router.patch("/{id}/members/{user_id}", response_model=WorkspaceMemberResponse)
async def update_workspace_member_role(
    id: UUID,
    user_id: UUID,
    role_in: WorkspaceMemberUpdateRole,
    _admin: WorkspaceMember = Depends(require_workspace_role(WorkspaceRole.ADMIN)),
    db: AsyncSession = Depends(get_db)
):
    existing = await get_workspace_member_record(db, id, user_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace member not found")

    existing.role = role_in.role
    await db.commit()

    stmt = (
        select(WorkspaceMember)
        .options(selectinload(WorkspaceMember.user))
        .where(WorkspaceMember.id == existing.id)
    )
    res = await db.execute(stmt)
    return res.scalar_one()
