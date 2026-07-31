from uuid import UUID
from typing import Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import settings
from app.core.security import decode_token
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.models.project import Project, ProjectMember

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

ROLE_HIERARCHY = {
    WorkspaceRole.MEMBER: 1,
    WorkspaceRole.PROJECT_MANAGER: 2,
    WorkspaceRole.ADMIN: 3
}

def role_at_least(user_role: WorkspaceRole, required_role: WorkspaceRole) -> bool:
    return ROLE_HIERARCHY.get(user_role, 0) >= ROLE_HIERARCHY.get(required_role, 0)

async def get_current_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    # Fallback to query param or cookie if Authorization header is missing
    if not token:
        token = request.cookies.get("access_token")
    if not token and "token" in request.query_params:
        token = request.query_params.get("token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Strip 'Bearer ' if provided in cookie
    if token.startswith("Bearer "):
        token = token[7:]

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id_str = payload.get("sub")
    if not user_id_str:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user ID in token")

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    return user

async def get_workspace_member_record(db: AsyncSession, workspace_id: UUID, user_id: UUID) -> Optional[WorkspaceMember]:
    stmt = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

def require_workspace_role(required_role: WorkspaceRole = WorkspaceRole.MEMBER, param_name: str = "id"):
    async def dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
    ) -> WorkspaceMember:
        workspace_id_raw = request.path_params.get(param_name)
        if not workspace_id_raw:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Missing workspace path param '{param_name}'")
        try:
            workspace_id = UUID(str(workspace_id_raw))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid workspace ID format")

        member = await get_workspace_member_record(db, workspace_id, current_user.id)
        if not member:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this workspace")

        if not role_at_least(member.role, required_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {required_role.value} permission or higher in workspace"
            )
        return member
    return dependency

async def get_project_member_record(db: AsyncSession, project_id: UUID, user_id: UUID) -> Optional[ProjectMember]:
    stmt = select(ProjectMember).where(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == user_id
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()

def require_project_role(required_role: WorkspaceRole = WorkspaceRole.MEMBER, param_name: str = "id"):
    async def dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
    ) -> ProjectMember:
        project_id_raw = request.path_params.get(param_name)
        if not project_id_raw:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Missing project path param '{param_name}'")
        try:
            project_id = UUID(str(project_id_raw))
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid project ID format")

        # Fetch project to get workspace_id
        stmt = select(Project).where(Project.id == project_id)
        res = await db.execute(stmt)
        project = res.scalar_one_or_none()
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

        # Check workspace membership first (Workspace Admins inherit project access)
        ws_member = await get_workspace_member_record(db, project.workspace_id, current_user.id)
        if not ws_member:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of the parent workspace")

        if ws_member.role == WorkspaceRole.ADMIN:
            proj_member = await get_project_member_record(db, project_id, current_user.id)
            if proj_member:
                return proj_member
            return ProjectMember(project_id=project_id, user_id=current_user.id, role=WorkspaceRole.ADMIN)

        proj_member = await get_project_member_record(db, project_id, current_user.id)
        if not proj_member:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this project")

        if not role_at_least(proj_member.role, required_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {required_role.value} permission or higher in project"
            )
        return proj_member
    return dependency
