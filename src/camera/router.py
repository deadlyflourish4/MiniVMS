import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.camera.schema import (
    CameraCreate,
    CameraUpdate,
    CameraStatusUpdate,
    CameraResponse,
    CameraListResponse,
)
from src.camera.service import read, write
from src.auth.dependencies import get_current_user, require_role
from src.auth.model import User, UserRole
from src.core.websocket import manager

router = APIRouter(
    prefix="/cameras",
    tags=["cameras"],  # Gom nhóm trong Swagger UI
)


@router.post(
    "",
    response_model=CameraResponse,
    status_code=status.HTTP_201_CREATED,  # 201 thay vì 200
)
async def create_camera(
    data: CameraCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Tạo camera mới."""
    # 1. Check trùng tên
    existing = await read.get_camera_by_name(db, data.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Camera with name '{data.name}' already exists",
        )
    # 2. Tạo camera
    return await write.create_camera(db, data)


@router.get("", response_model=CameraListResponse)
async def list_cameras(
    is_active: Optional[bool] = None,  # Query param: ?is_active=true
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lấy danh sách cameras."""
    cameras, total = await read.list_cameras(db, is_active, skip, limit)
    return CameraListResponse(
        items=cameras,  # Pydantic tự convert Camera ORM → CameraResponse (nhờ from_attributes)
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{camera_id}", response_model=CameraResponse)
async def get_camera(
    camera_id: uuid.UUID,  # FastAPI tự parse path param thành UUID
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lấy 1 camera theo ID."""
    camera = await read.get_camera_by_id(db, camera_id)
    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )
    return camera


@router.put("/{camera_id}", response_model=CameraResponse)
async def update_camera(
    camera_id: uuid.UUID,
    data: CameraUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Full update camera."""
    camera = await read.get_camera_by_id(db, camera_id)
    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )
    return await write.update_camera(db, camera, data)

# -- PATCH -- 

@router.patch("/{camera_id}/status", response_model=CameraResponse)
async def update_camera_status(
    camera_id: uuid.UUID,
    data: CameraStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update chỉ status + broadcast qua websocket."""
    camera = await read.get_camera_by_id(db, camera_id)
    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )
    updated = await write.update_camera_status(db, camera, data)
    
    await manager.broadcast("camera_status", {
        "type": "CAMERA_STATUS_CHANGED",
        "camera_id": str(updated.id),
        "camera_name": updated.name,
        "old_status": camera.status.value,
        "new_status": updated.status.value,
    })

    return updated

@router.delete("/{camera_id}")
async def delete_camera(
    camera_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN))
):
    """Soft delete — set is_active = False."""
    camera = await read.get_camera_by_id(db, camera_id)
    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Camera not found",
        )
    await write.delete_camera(db, camera)
    return {"message": "Camera deactivated successfully"}
