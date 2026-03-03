from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.model import User
from src.auth.schema import UserCreate
from src.core.security import hash_password


async def create_user(
    db: AsyncSession,
    data: UserCreate,
) -> User:
    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),  # ← Hash trước khi lưu!
        role=data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user
