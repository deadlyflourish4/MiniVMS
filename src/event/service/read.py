from typing import Tuple
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import func, select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from src.event.model import AIEvent, EventType

async def get_event_by_id(
    db: AsyncSession,
    event_id: uuid.UUID,
) -> AIEvent | None:
    result = await db.execute(
        select(AIEvent)
        .options(joinedload(AIEvent.camera))
        .where(AIEvent.id == event_id)
    )

    return result.scalar_one_or_none()

async def list_events(
    db: AsyncSession,
    camera_id: uuid.UUID | None = None,
    event_types: list[EventType] | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    min_confidence: float | None = None,
    cursor_occurred_at: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = 20,
) -> tuple[tuple[AIEvent], bool]:
    query = select(AIEvent)

    conditions = []

    if camera_id:
        conditions.append(AIEvent.camera_id == camera_id)

    if event_types:
        conditions.append(AIEvent.event_type.in_(event_types))

    if start_time: 
        conditions.append(AIEvent.occurred_at >= start_time)

    if end_time:
        conditions.append(AIEvent.occurred_at <= end_time)

    if min_confidence is not None:
        conditions.append(AIEvent.confidence >= min_confidence)
        
    # === CURSOR PAGINATION ===
    if cursor_occurred_at and cursor_id:
        conditions.append(
            (AIEvent.occurred_at, AIEvent.id) <
            (cursor_occurred_at, cursor_id)
        )

    if conditions:
        query = query.where(and_(*conditions))

    query = (
        query
        .order_by(AIEvent.occurred_at.desc(), AIEvent.id.desc())
        .limit(limit + 1)
    )

    result = await db.execute(query)
    events = list(result.scalars().all())

    has_more = len(events) > limit
    if has_more:
        events = events[:limit]

    return events, has_more

async def get_event_summary(
    db: AsyncSession,
    start_time: datetime,
    end_time: datetime,
) -> list[tuple]:
    result = await db.execute(
        select(AIEvent.event_type, func.count().label("count"))
        .where(
            and_(
                AIEvent.occurred_at >= start_time,
                AIEvent.occurred_at <= end_time,
            )
        )
        .group_by(AIEvent.event_type)
    )

    return result.all()