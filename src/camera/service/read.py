import uuid
from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.camera.model import Camera

async def get_camera_by_id(
    db: AsyncSession,
    camera_id: uuid.UUID
) -> Camera | None:
    result = await db.execute(
        select(Camera).where(Camera.id == camera_id)
    )

    return result.scalar_one_or_none()

async def get_camera_by_name(
    db: AsyncSession,
    name: str,
) -> Camera | None:
    result = await db.execute(
        select(Camera).where(Camera.name == name)
    )
    return result.scalar_one_or_none()

async def list_cameras(
    db: AsyncSession,
    is_active: Optional[bool] = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[Camera], int]:
    query = select(Camera)
    count_query = select(func.count()).select_from(Camera)

    if is_active is not None:
        query = query.where(Camera.is_active == is_active)
        count_query = count_query.where(Camera.is_active == is_active)

    # Đếm tổng (trước pagination)
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Áp dụng pagination
    query = query.offset(skip).limit(limit).order_by(Camera.created_at.desc())
    result = await db.execute(query)
    cameras = list(result.scalars().all())
    # scalars() → lấy object (không phải Row tuple)
    # all() → list tất cả results
    return cameras, total

    