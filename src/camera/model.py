import enum
from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.model import BaseModel
class CameraStatus(str, enum.Enum):
    """Enum cho trạng thái camera."""
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    UNKNOWN = "UNKNOWN"
class Camera(BaseModel):
    __tablename__ = "cameras"  # Tên bảng trong PostgreSQL
    name: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    rtsp_url: Mapped[str] = mapped_column(
        String(500), nullable=False
    )
    location: Mapped[str | None] = mapped_column(
        String(255), nullable=True, default=None
    )
    is_active: Mapped[bool] = mapped_column(
        default=True
    )
    status: Mapped[CameraStatus] = mapped_column(
        default=CameraStatus.UNKNOWN
    )
    
    # Relationship: 1 camera có nhiều events
    events = relationship("AIEvent", back_populates="camera", lazy="noload")

    # Composite index — tối ưu query filter by (is_active, status)
    __table_args__ = (
        Index("ix_camera_active_status", "is_active", "status"),
    )