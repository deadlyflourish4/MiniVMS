import enum
import uuid
from datetime import datetime
from sqlalchemy import (
    ForeignKey, Index, String, Float, DateTime, Text,
    func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.model import BaseModel

class EventType(str, enum.Enum):
    FACE_RECOGNIZED = "FACE_RECOGNIZED"
    INTRUSION = "INTRUSION"
    LOITERING = "LOITERING"
    ANPR = "ANPR"
    CROWD = "CROWD"

class AIEvent(BaseModel):
    __tablename__ = "ai_events"

    camera_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cameras.id", ondelete="CASCADE"),
        nullable=False,
    )

    event_type: Mapped[EventType] = mapped_column(nullable=False)
    confidence: Mapped[float] = mapped_column(
        Float, nullable=False,
    )
    snapshot_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",      # Tên cột trong DB là "metadata"
        JSONB,
        nullable=True,
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,  # Index riêng cho occurred_at (query by time range)
    )

    camera = relationship("Camera", back_populates="events", lazy="noload")
    __table_args__ = (
        Index(
            "ix_events_face_recognized",
            "camera_id",
            "occurred_at",
            postgresql_where=text("event_type = 'FACE_RECOGNIZED'"),
        ),
    )
    