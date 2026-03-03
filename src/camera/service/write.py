import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.camera.model import Camera, CameraStatus
from src.camera.schema import CameraCreate, CameraUpdate, CameraStatusUpdate


async def create_camera(
    db: AsyncSession,
    data: CameraCreate,
) -> Camera:
    """Tạo camera mới. Caller phải check trùng tên trước khi gọi."""
    camera = Camera(
        name=data.name,
        rtsp_url=data.rtsp_url,
        location=data.location,
    )
    db.add(camera)          # Đánh dấu "cần INSERT" — chưa ghi DB
    await db.commit()       # Ghi vào DB (execute INSERT statement)
    await db.refresh(camera)  # Đọc lại từ DB để lấy id, created_at, updated_at
    return camera


async def update_camera(
    db: AsyncSession,
    camera: Camera,           # Object đã lấy từ DB
    data: CameraUpdate,
) -> Camera:
    """Update camera — chỉ thay đổi fields được gửi (không None)."""
    update_data = data.model_dump(exclude_unset=True)
    # model_dump(exclude_unset=True):
    #   Input:  {"name": "New Name", "rtsp_url": None}
    #           → name được set, rtsp_url KHÔNG được set (default)
    #   Output: {"name": "New Name"}
    #           → chỉ chứa fields user thực sự gửi

    for field, value in update_data.items():
        setattr(camera, field, value)  # camera.name = "New Name"

    await db.commit()
    await db.refresh(camera)
    return camera


async def update_camera_status(
    db: AsyncSession,
    camera: Camera,
    data: CameraStatusUpdate,
) -> Camera:
    """Update chỉ status field."""
    camera.status = data.status
    await db.commit()
    await db.refresh(camera)
    return camera


async def delete_camera(
    db: AsyncSession,
    camera: Camera,
) -> Camera:
    """Soft delete — set is_active = False, KHÔNG xóa record."""
    camera.is_active = False
    await db.commit()
    await db.refresh(camera)
    return camera
