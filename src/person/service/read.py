import uuid
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.person.model import Person, PersonType


async def get_person_by_id(
    db: AsyncSession, person_id: uuid.UUID
) -> Person | None:
    result = await db.execute(
        select(Person).where(Person.id == person_id)
    )
    return result.scalar_one_or_none()


async def list_persons(
    db: AsyncSession,
    person_type: PersonType | None = None,
    department: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[Person], int]:
    query = select(Person)
    count_query = select(func.count()).select_from(Person)

    if person_type:
        query = query.where(Person.person_type == person_type)
        count_query = count_query.where(Person.person_type == person_type)

    if department:
        query = query.where(Person.department == department)
        count_query = count_query.where(Person.department == department)

    total = (await db.execute(count_query)).scalar_one()
    query = query.offset(skip).limit(limit).order_by(Person.created_at.desc())
    result = await db.execute(query)

    return list(result.scalars().all()), total
