import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from src.person.schema import PersonResponse


class FaceEmbeddingResponse(BaseModel):
    id: uuid.UUID
    person_id: uuid.UUID
    image_url: str
    embedding_dim: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FaceSearchRequest(BaseModel):
    query_vector: list[float] = Field(..., min_length=128, max_length=128)
    top_k: int = Field(default=5, ge=1, le=20)


class FaceSearchResult(BaseModel):
    person: PersonResponse
    score: float          # Cosine similarity 0.0 - 1.0
    embedding_id: str
