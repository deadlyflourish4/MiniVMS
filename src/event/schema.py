import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field
from src.event.model import EventType
from src.camera.schema import CameraResponse

class EventCreate(BaseModel):
    camera_id: uuid.UUID
    event_type: EventType
    confidence: float = Field(..., ge=0, le=1)
    snapshot_url: str | None = None
    metadata_: dict[str, Any] | None = Field(default=None, alias="metadata")
    occurred_at: datetime | None = None
    model_config = ConfigDict(populate_by_name=True)

class EventBulkCreate(BaseModel):
    events: list[EventCreate] = Field(..., max_length=100)

# === FILTER ===

class EventFilter(BaseModel):
    camera_id: uuid.UUID | None = None
    event_types: list[EventType] | None = None  # Multi-select filter
    start_time: datetime | None = None
    end_time: datetime | None = None
    min_confidence: float | None = Field(default=None, ge=0.0, le=1.0)

# === OUTPUT ===

class EventResponse(BaseModel):
    id: uuid.UUID
    camera_id: uuid.UUID
    event_type: EventType
    confidence: float
    snapshot_url: str | None
    metadata_: dict[str, Any] | None = Field(alias="metadata")
    occurred_at: datetime
    created_at: datetime
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class EventDetailResponse(EventResponse):
    """Event + camera info (dùng joinedload)."""
    camera: CameraResponse | None = None

class EventListResponse(BaseModel):
    items: list[EventResponse]
    next_cursor: str | None = None  # Cursor cho trang tiếp theo
    has_more: bool
    
class EventSummary(BaseModel):
    event_type: EventType
    count: int