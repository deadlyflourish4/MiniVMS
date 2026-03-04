from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.event.model import AIEvent
from src.event.schema import EventCreate


async def create_event(
    db: AsyncSession,
    data: EventCreate,
) -> AIEvent:
    """Tạo 1 event."""
    event = AIEvent(
        camera_id=data.camera_id,
        event_type=data.event_type,
        confidence=data.confidence,
        snapshot_url=data.snapshot_url,
        metadata_=data.metadata_,
        occurred_at=data.occurred_at,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def bulk_create_events(
    db: AsyncSession,
    events_data: list[EventCreate],
) -> int:
    """
    Bulk insert — 1 statement cho tất cả events.
    Returns: số events đã insert.
    """
    values = [
        {
            "camera_id": e.camera_id,
            "event_type": e.event_type,
            "confidence": e.confidence,
            "snapshot_url": e.snapshot_url,
            "metadata_": e.metadata_,
            "occurred_at": e.occurred_at,
        }
        for e in events_data
    ]

    await db.execute(insert(AIEvent), values)
    await db.commit()
    # insert(AIEvent).values(values) tạo 1 câu SQL:
    # INSERT INTO ai_events (...) VALUES (...), (...), (...), ...
    # Nhanh hơn nhiều so với N lần INSERT riêng lẻ

    return len(values)
