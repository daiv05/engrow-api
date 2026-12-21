from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserProfile(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    avatar_data: str | None
    created_at: datetime
    is_superadmin: bool

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=100)
    avatar_data: str | None = Field(default=None, max_length=2_000_000)


class AuthUserResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserProfile
