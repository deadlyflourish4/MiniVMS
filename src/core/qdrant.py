import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue,
)

from src.core.config import settings


class QdrantService:
    """Async Qdrant client wrapper — Singleton."""

    def __init__(self):
        self.client: AsyncQdrantClient | None = None

    async def connect(self):
        """Kết nối Qdrant + tạo collection nếu chưa có."""
        self.client = AsyncQdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
        )

        # Tạo collection faces nếu chưa tồn tại
        collections = await self.client.get_collections()
        existing = [c.name for c in collections.collections]

        if settings.QDRANT_COLLECTION_FACES not in existing:
            await self.client.create_collection(
                collection_name=settings.QDRANT_COLLECTION_FACES,
                vectors_config=VectorParams(
                    size=settings.FACE_EMBEDDING_DIM,
                    distance=Distance.COSINE,
                ),
            )

    async def disconnect(self):
        if self.client:
            await self.client.close()

    async def upsert_embedding(
        self,
        collection: str,
        point_id: str,
        vector: list[float],
        payload: dict,
    ):
        """Insert hoặc update 1 vector point."""
        await self.client.upsert(
            collection_name=collection,
            points=[
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            ],
        )

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 5,
        person_id: str | None = None,
    ) -> list:
        """
        Tìm top-K vectors gần nhất.
        Optional: filter theo person_id.
        """
        query_filter = None
        if person_id:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="person_id",
                        match=MatchValue(value=person_id),
                    )
                ]
            )

        results = await self.client.query_points(
            collection_name=collection,
            query=query_vector,
            limit=top_k,
            query_filter=query_filter,
        )
        return results.points

    async def delete_points(
        self,
        collection: str,
        point_ids: list[str],
    ):
        """Xoá points theo IDs."""
        await self.client.delete(
            collection_name=collection,
            points_selector=point_ids,
        )


# Singleton
qdrant = QdrantService()
