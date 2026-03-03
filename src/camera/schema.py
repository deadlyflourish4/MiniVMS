import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.camera.model import CameraStatus


# === INPUT SCHEMAS ===

class CameraCreate(BaseModel):
    """Schema cho POST /cameras — tạo camera mới."""
    name: str = Field(
        ...,                    # ... = required
        max_length=255,
        examples=["Camera Lobby"],
    )
    rtsp_url: str = Field(
        ...,
        max_length=500,
        examples=["rtsp://192.168.1.100:554/stream1"],
    )
    location: str | None = Field(
        default=None,
        max_length=255,
        examples=["Building A, Floor 1"],
    )


class CameraUpdate(BaseModel):
    """Schema cho PUT /cameras/{id} — update toàn bộ."""
    name: str | None = Field(default=None, max_length=255)
    rtsp_url: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, max_length=255)


class CameraStatusUpdate(BaseModel):
    """Schema cho PATCH /cameras/{id}/status — chỉ update status."""
    status: CameraStatus


# === OUTPUT SCHEMAS ===

class CameraResponse(BaseModel):
    """Schema trả về cho 1 camera."""
    id: uuid.UUID
    name: str
    rtsp_url: str
    location: str | None
    is_active: bool
    status: CameraStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
    # ↑ Cho phép: CameraResponse.model_validate(camera_orm_object)


class CameraListResponse(BaseModel):
    """Schema trả về cho danh sách cameras + pagination."""
    items: list[CameraResponse]
    total: int
    skip: int
    limit: int
