import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.person.model import PersonType


class PersonCreate(BaseModel):
    name: str = Field(..., max_length=255)
    department: str | None = Field(default=None, max_length=255)
    person_type: PersonType = PersonType.STAFF
    id_number: str | None = Field(default=None, max_length=50)


class PersonUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    department: str | None = Field(default=None, max_length=255)
    person_type: PersonType | None = None
    id_number: str | None = Field(default=None, max_length=50)


class PersonResponse(BaseModel):
    id: uuid.UUID
    name: str
    department: str | None
    person_type: PersonType
    id_number: str | None
    profile_image_url: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PersonListResponse(BaseModel):
    items: list[PersonResponse]
    total: int
    skip: int
    limit: int
