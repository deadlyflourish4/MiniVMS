import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.model import BaseModel


class FaceEmbedding(BaseModel):
    __tablename__ = "face_embeddings"

    person_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("persons.id", ondelete="CASCADE"),
        nullable=False,
    )
    image_url: Mapped[str] = mapped_column(
        String(500), nullable=False,
    )
    embedding_dim: Mapped[int] = mapped_column(
        Integer, nullable=False, default=128,
    )

    # Relationship
    person = relationship("Person", lazy="noload")
