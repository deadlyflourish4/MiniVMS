import enum
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from src.core.model import BaseModel

class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    OPERATOR = "OPERATOR"
    VIEWER = "VIEWER"

class User(BaseModel):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    role: Mapped[UserRole] = mapped_column(
        default=UserRole.VIEWER
    )
    is_active: Mapped[bool] = mapped_column(
        default=True
    )