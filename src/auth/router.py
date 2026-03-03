from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from src.auth.schema import LoginRequest, UserCreate, UserResponse
from src.auth.model import User
from src.auth.service import read, write
from src.auth.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(
    data: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Login → set JWT cookies."""
    # 1. Tìm user
    user = await read.get_user_by_email(db, data.email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # 2. Verify password
    if not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # 3. Tạo tokens
    token_data = {"sub": str(user.id)}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    # 4. Set cookies
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,       # JS không đọc được → chống XSS
        secure=False,        # True trong production (HTTPS only)
        samesite="lax",      # Chống CSRF cơ bản
        max_age=1800,        # 30 phút (giây)
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=604800,      # 7 ngày (giây)
    )

    return {"message": "Login successful", "user": UserResponse.model_validate(user)}


@router.post("/refresh")
async def refresh_token(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Dùng refresh token để cấp access token mới."""
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No refresh token",
        )

    payload = decode_token(token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # Cấp access token mới
    new_access_token = create_access_token({"sub": payload["sub"]})
    response.set_cookie(
        key="access_token",
        value=new_access_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=1800,
    )

    return {"message": "Token refreshed"}


@router.post("/logout")
async def logout(response: Response):
    """Xoá cookies → logout."""
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"message": "Logged out"}


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """Trả info user hiện tại. Requires valid access token."""
    return current_user


# === TIỆN ÍCH: Tạo user (dùng để seed data) ===
@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """Tạo user mới. Dùng để seed admin lần đầu."""
    existing = await read.get_user_by_email(db, data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )
    user = await write.create_user(db, data)
    return user
