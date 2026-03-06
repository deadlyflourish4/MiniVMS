import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import File, Form, UploadFile

from src.core.database import get_db
from src.auth.dependencies import get_current_user, require_role
from src.auth.model import User, UserRole
from src.event.model import EventType
from src.event.schema import (
    EventCreate,
    EventBulkCreate,
    EventResponse,
    EventDetailResponse,
    EventListResponse,
    EventSummary,
)
from src.event.service import read, write
from src.core.websocket import manager
from src.core.storage import storage

from src.core.config import settings

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=201)
async def create_event(
    camera_id: uuid.UUID = Form(...),
    event_type: EventType = Form(...),
    confidence: float = Form(...),
    snapshot: UploadFile | None = File(default=None),  # Optional file
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.OPERATOR)),
):
    """Tạo event, optionally upload snapshot."""
    snapshot_url = None
    # Upload snapshot nếu có
    if snapshot:
        key = f"events/{uuid.uuid4()}{_get_extension(snapshot.filename)}"
        file_data = await snapshot.read()
        snapshot_url = await storage.upload_file(
            bucket=settings.MINIO_BUCKET_SNAPSHOTS,
            key=key,
            data=file_data,
            content_type=snapshot.content_type or "image/jpeg",
        )
    # Tạo event
    from src.event.schema import EventCreate
    data = EventCreate(
        camera_id=camera_id,
        event_type=event_type,
        confidence=confidence,
        snapshot_url=snapshot_url,
    )
    event = await write.create_event(db, data)
    # Broadcast WebSocket
    await manager.broadcast("events", {
        "type": "NEW_EVENT",
        "event_id": str(event.id),
        "event_type": event.event_type.value,
    })
    return event

def _get_extension(filename: str | None) -> str:
    """Lấy extension từ filename. VD: 'photo.jpg' → '.jpg'"""
    if not filename or "." not in filename:
        return ".jpg"
    return "." + filename.rsplit(".", 1)[1].lower()
    
@router.get("", response_model=EventListResponse)
async def list_events(
    camera_id: uuid.UUID | None = None,
    event_types: list[EventType] | None = Query(default=None),
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    min_confidence: float | None = None,
    cursor_occurred_at: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = Query(default=20, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List events với filters + cursor pagination."""
    events, has_more = await read.list_events(
        db,
        camera_id=camera_id,
        event_types=event_types,
        start_time=start_time,
        end_time=end_time,
        min_confidence=min_confidence,
        cursor_occurred_at=cursor_occurred_at,
        cursor_id=cursor_id,
        limit=limit,
    )

    # Build next cursor
    next_cursor = None
    if has_more and events:
        last = events[-1]
        next_cursor = f"{last.occurred_at.isoformat()}|{last.id}"
        # Cursor format: "2026-03-04T10:00:00+00:00|abc-uuid"

    return EventListResponse(
        items=events,
        next_cursor=next_cursor,
        has_more=has_more,
    )


@router.get("/summary", response_model=list[EventSummary])
async def event_summary(
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Event count per type (for dashboard chart)."""
    if not start_time:
        start_time = datetime.now(timezone.utc) - timedelta(hours=24)
    if not end_time:
        end_time = datetime.now(timezone.utc)

    rows = await read.get_event_summary(db, start_time, end_time)
    return [
        EventSummary(event_type=row.event_type, count=row.count)
        for row in rows
    ]


@router.get("/{event_id}", response_model=EventDetailResponse)
async def get_event(
    event_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get event with camera details."""
    event = await read.get_event_by_id(db, event_id)
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    return event


@router.post("/bulk", status_code=201)
async def bulk_create_events(
    data: EventBulkCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.OPERATOR)),
):
    """Bulk insert events (max 100)."""
    count = await write.bulk_create_events(db, data.events)
    return {"message": f"Inserted {count} events"}
