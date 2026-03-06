from sqlalchemy.ext.asyncio import AsyncSession

from src.person.model import Person
from src.person.schema import PersonCreate, PersonUpdate


async def create_person(
    db: AsyncSession,
    data: PersonCreate,
    profile_image_url: str | None = None,
) -> Person:
    person = Person(
        name=data.name,
        department=data.department,
        person_type=data.person_type,
        id_number=data.id_number,
        profile_image_url=profile_image_url,
    )
    db.add(person)
    await db.commit()
    await db.refresh(person)
    return person


async def update_person(
    db: AsyncSession,
    person: Person,
    data: PersonUpdate,
    profile_image_url: str | None = None,
) -> Person:
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(person, field, value)

    if profile_image_url is not None:
        person.profile_image_url = profile_image_url

    await db.commit()
    await db.refresh(person)
    return person


async def delete_person(db: AsyncSession, person: Person):
    await db.delete(person)  # Hard delete — không phải soft delete
    await db.commit()
