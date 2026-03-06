from io import BytesIO

from miniopy_async import Minio

from src.core.config import settings


class StorageService:
    """Async MinIO client wrapper."""

    def __init__(self):
        self.client: Minio | None = None

    async def connect(self):
        """Kết nối MinIO + tạo buckets nếu chưa có."""
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )

        # Tạo buckets nếu chưa tồn tại
        for bucket in [
            settings.MINIO_BUCKET_SNAPSHOTS,
            settings.MINIO_BUCKET_PERSONNEL,
        ]:
            exists = await self.client.bucket_exists(bucket)
            if not exists:
                await self.client.make_bucket(bucket)

    async def upload_file(
        self,
        bucket: str,
        key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """
        Upload file → trả URL.
        key = path trong bucket, VD: "events/abc-123.jpg"
        """
        await self.client.put_object(
            bucket_name=bucket,
            object_name=key,
            data=BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"http://{settings.MINIO_ENDPOINT}/{bucket}/{key}"

    async def delete_file(self, bucket: str, key: str):
        """Xoá file khỏi MinIO."""
        await self.client.remove_object(bucket, key)

    async def generate_presigned_url(
        self,
        bucket: str,
        key: str,
        expires_in: int = 3600,
    ) -> str:
        """Tạo URL tạm (có chữ ký) — hết hạn sau expires_in giây."""
        from datetime import timedelta
        return await self.client.presigned_get_object(
            bucket, key, expires=timedelta(seconds=expires_in)
        )


# Singleton
storage = StorageService()
