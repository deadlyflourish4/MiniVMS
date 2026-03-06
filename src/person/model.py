import enum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.model import BaseModel


class PersonType(str, enum.Enum):
    STAFF = "STAFF"
    GUEST = "GUEST"


class Person(BaseModel):
    __tablename__ = "persons"

    name: Mapped[str] = mapped_column(
        String(255), nullable=False,
    )
    department: Mapped[str | None] = mapped_column(
        String(255), nullable=True,
    )
    person_type: Mapped[PersonType] = mapped_column(
        default=PersonType.STAFF,
    )
    id_number: Mapped[str | None] = mapped_column(
        String(50), unique=True, nullable=True,
    )
    profile_image_url: Mapped[str | None] = mapped_column(
        String(500), nullable=True,
    )
