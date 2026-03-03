import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from src.auth.model import UserRole

class LoginRequest(BaseModel):
    email: str = Field(..., examples=["admin@minivms.com"])
    password: str = Field(..., min_length=6)

class UserCreate(BaseModel):
    """Dùng để seed user hoặc admin tạo user."""
    email: str = Field(..., examples=["admin@minivms.com"])
    password: str = Field(..., min_length=6)
    role: UserRole = UserRole.VIEWER
    
class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)