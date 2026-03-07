import uuid
import random

from fastapi import (
    APIRouter, Depends, File, HTTPException, UploadFile, status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.storage import storage
from src.core.qdrant import qdrant
from src.core.config import settings
from src.auth.dependencies import get_current_user
from src.auth.model import User
from src.face.model import FaceEmbedding
from src.face.schema import (
    FaceEmbeddingResponse, FaceSearchRequest, FaceSearchResult,
)
from src.person.service.read import get_person_by_id

router = APIRouter(prefix="/faces", tags=["faces"])


@router.post(
    "/persons/{person_id}/embeddings",
    response_model=FaceEmbeddingResponse,
    status_code=201,
)
async def upload_face_embedding(
    person_id: uuid.UUID,
    image: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload face image → mock embedding → store in MinIO + Qdrant + PostgreSQL.
    """
    # 1. Check person exists
    person = await get_person_by_id(db, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")

    # 2. Upload image to MinIO
    ext = _get_ext(image.filename)
    key = f"faces/{person_id}/{uuid.uuid4()}{ext}"
    file_data = await image.read()
    image_url = await storage.upload_file(
        settings.MINIO_BUCKET_PERSONNEL, key, file_data,
        content_type=image.content_type or "image/jpeg",
    )

    # 3. Generate MOCK embedding (real system uses AI model)
    mock_vector = [random.uniform(-1, 1) for _ in range(settings.FACE_EMBEDDING_DIM)]

    # 4. Save metadata to PostgreSQL
    embedding = FaceEmbedding(
        person_id=person_id,
        image_url=image_url,
        embedding_dim=settings.FACE_EMBEDDING_DIM,
    )
    db.add(embedding)
    await db.commit()
    await db.refresh(embedding)

    # 5. Upsert vector to Qdrant
    await qdrant.upsert_embedding(
        collection=settings.QDRANT_COLLECTION_FACES,
        point_id=str(embedding.id),
        vector=mock_vector,
        payload={
            "person_id": str(person_id),
            "embedding_id": str(embedding.id),
            "person_name": person.name,
        },
    )

    return embedding


@router.post("/search", response_model=list[FaceSearchResult])
async def search_faces(
    data: FaceSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Search nearest face embeddings by vector.
    Returns ranked results with person details.
    """
    # 1. Search Qdrant
    results = await qdrant.search(
        collection=settings.QDRANT_COLLECTION_FACES,
        query_vector=data.query_vector,
        top_k=data.top_k,
    )

    # 2. Fetch person details from PostgreSQL
    search_results = []
    for point in results:
        person_id = point.payload.get("person_id")
        if not person_id:
            continue

        person = await get_person_by_id(db, uuid.UUID(person_id))
        if person:
            search_results.append(
                FaceSearchResult(
                    person=person,
                    score=point.score,
                    embedding_id=point.payload.get("embedding_id", ""),
                )
            )

    return search_results


@router.delete("/embeddings/{embedding_id}", status_code=204)
async def delete_face_embedding(
    embedding_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete embedding from PostgreSQL + Qdrant + MinIO."""
    from sqlalchemy import select

    result = await db.execute(
        select(FaceEmbedding).where(FaceEmbedding.id == embedding_id)
    )
    embedding = result.scalar_one_or_none()
    if not embedding:
        raise HTTPException(status_code=404, detail="Embedding not found")

    # Delete from Qdrant
    await qdrant.delete_points(
        settings.QDRANT_COLLECTION_FACES,
        [str(embedding_id)],
    )

    # Delete image from MinIO
    if embedding.image_url:
        key = embedding.image_url.split("/", 4)[-1]
        try:
            await storage.delete_file(settings.MINIO_BUCKET_PERSONNEL, key)
        except Exception:
            pass

    # Delete from PostgreSQL
    await db.delete(embedding)
    await db.commit()


def _get_ext(filename: str | None) -> str:
    if not filename or "." not in filename:
        return ".jpg"
    return "." + filename.rsplit(".", 1)[1].lower()
