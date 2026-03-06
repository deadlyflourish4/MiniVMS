import uuid
from typing import Optional

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException,
    UploadFile, status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.storage import storage
from src.core.config import settings
from src.auth.dependencies import get_current_user, require_role
from src.auth.model import User, UserRole
from src.person.model import PersonType
from src.person.schema import (
    PersonCreate, PersonUpdate, PersonResponse, PersonListResponse,
)
from src.person.service import read, write

router = APIRouter(prefix="/persons", tags=["persons"])


@router.post("", response_model=PersonResponse, status_code=201)
async def create_person(
    name: str = Form(...),
    department: str | None = Form(default=None),
    person_type: PersonType = Form(default=PersonType.STAFF),
    id_number: str | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Tạo person + upload profile image."""
    image_url = None
    if image:
        key = f"persons/{uuid.uuid4()}{_get_ext(image.filename)}"
        file_data = await image.read()
        image_url = await storage.upload_file(
            settings.MINIO_BUCKET_PERSONNEL, key, file_data,
            content_type=image.content_type or "image/jpeg",
        )

    data = PersonCreate(
        name=name, department=department,
        person_type=person_type, id_number=id_number,
    )
    return await write.create_person(db, data, image_url)


@router.get("", response_model=PersonListResponse)
async def list_persons(
    person_type: PersonType | None = None,
    department: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    persons, total = await read.list_persons(
        db, person_type, department, skip, limit,
    )
    return PersonListResponse(
        items=persons, total=total, skip=skip, limit=limit,
    )


@router.put("/{person_id}", response_model=PersonResponse)
async def update_person(
    person_id: uuid.UUID,
    name: str | None = Form(default=None),
    department: str | None = Form(default=None),
    person_type: PersonType | None = Form(default=None),
    id_number: str | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    person = await read.get_person_by_id(db, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")

    image_url = None
    if image:
        # Xoá ảnh cũ nếu có
        if person.profile_image_url:
            old_key = person.profile_image_url.split("/", 4)[-1]  # Extract key
            try:
                await storage.delete_file(settings.MINIO_BUCKET_PERSONNEL, old_key)
            except Exception:
                pass  # Ignore if old file not found

        key = f"persons/{uuid.uuid4()}{_get_ext(image.filename)}"
        file_data = await image.read()
        image_url = await storage.upload_file(
            settings.MINIO_BUCKET_PERSONNEL, key, file_data,
            content_type=image.content_type or "image/jpeg",
        )

    data = PersonUpdate(
        name=name, department=department,
        person_type=person_type, id_number=id_number,
    )
    return await write.update_person(db, person, data, image_url)


@router.delete("/{person_id}")
async def delete_person(
    person_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    """Hard delete — xoá person + ảnh trong MinIO."""
    person = await read.get_person_by_id(db, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")

    # Xoá ảnh MinIO
    if person.profile_image_url:
        old_key = person.profile_image_url.split("/", 4)[-1]
        try:
            await storage.delete_file(settings.MINIO_BUCKET_PERSONNEL, old_key)
        except Exception:
            pass

    await write.delete_person(db, person)
    return {"message": "Person deleted"}


def _get_ext(filename: str | None) -> str:
    if not filename or "." not in filename:
        return ".jpg"
    return "." + filename.rsplit(".", 1)[1].lower()
