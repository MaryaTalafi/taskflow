from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import settings
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.permissions import get_current_user
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.models.project import Project, ProjectMember, ProjectStatus
from app.models.board import Board, Column
from app.schemas.user import UserCreate, UserResponse
from app.schemas.auth import LoginRequest, TokenResponse, RefreshTokenRequest

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    stmt = select(User).where(User.email == user_in.email.lower())
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )

    user = User(
        email=user_in.email.lower(),
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        avatar_url=user_in.avatar_url
    )
    db.add(user)
    await db.flush()

    # Automatically create default workspace and project for seamless onboarding
    default_workspace = Workspace(
        name=f"{user.full_name}'s Workspace",
        description="Default workspace created automatically.",
        owner_id=user.id
    )
    db.add(default_workspace)
    await db.flush()

    ws_member = WorkspaceMember(
        workspace_id=default_workspace.id,
        user_id=user.id,
        role=WorkspaceRole.ADMIN
    )
    db.add(ws_member)

    default_project = Project(
        workspace_id=default_workspace.id,
        name="Getting Started",
        description="Welcome project!",
        color="#4F46E5",
        status=ProjectStatus.ACTIVE,
        created_by=user.id
    )
    db.add(default_project)
    await db.flush()

    proj_member = ProjectMember(
        project_id=default_project.id,
        user_id=user.id,
        role=WorkspaceRole.ADMIN
    )
    db.add(proj_member)

    default_board = Board(project_id=default_project.id)
    db.add(default_board)
    await db.flush()

    # Create standard Kanban columns
    columns = [
        Column(board_id=default_board.id, name="To Do", order=1.0),
        Column(board_id=default_board.id, name="In Progress", order=2.0),
        Column(board_id=default_board.id, name="In Review", order=3.0),
        Column(board_id=default_board.id, name="Done", order=4.0),
    ]
    db.add_all(columns)

    await db.commit()
    await db.refresh(user)
    return user

@router.post("/login", response_model=TokenResponse)
async def login(
    login_in: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    stmt = select(User).where(User.email == login_in.email.lower())
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(login_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )

    access_token = create_access_token(subject=str(user.id))
    refresh_token_str = create_refresh_token(subject=str(user.id))

    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    db_refresh_token = RefreshToken(
        user_id=user.id,
        token=refresh_token_str,
        expires_at=expires_at,
        is_revoked=False
    )
    db.add(db_refresh_token)
    await db.commit()

    # Set refresh token in httpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token_str,
        httponly=True,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        samesite="lax",
        secure=False # Set to True in production with HTTPS
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        refresh_token=refresh_token_str,
        user=user
    )

@router.post("/refresh", response_model=dict)
async def refresh(
    request: Request,
    response: Response,
    body: Optional[RefreshTokenRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    token_str = None
    if body and body.refresh_token:
        token_str = body.refresh_token
    else:
        token_str = request.cookies.get("refresh_token")

    if not token_str:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing")

    payload = decode_token(token_str)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    stmt = select(RefreshToken).where(
        RefreshToken.token == token_str,
        RefreshToken.is_revoked == False
    )
    res = await db.execute(stmt)
    db_token = res.scalar_one_or_none()

    if not db_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked or invalid")

    if db_token.expires_at.tzinfo is None:
        db_token.expires_at = db_token.expires_at.replace(tzinfo=timezone.utc)

    if db_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    user_id = payload.get("sub")
    new_access_token = create_access_token(subject=user_id)

    return {"access_token": new_access_token, "token_type": "bearer"}

@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    body: Optional[RefreshTokenRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    token_str = None
    if body and body.refresh_token:
        token_str = body.refresh_token
    else:
        token_str = request.cookies.get("refresh_token")

    if token_str:
        stmt = select(RefreshToken).where(RefreshToken.token == token_str)
        res = await db.execute(stmt)
        db_token = res.scalar_one_or_none()
        if db_token:
            db_token.is_revoked = True
            await db.commit()

    response.delete_cookie("refresh_token")
    return {"message": "Successfully logged out"}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
