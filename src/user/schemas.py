from fastapi import HTTPException, status
from typing import Optional
from uuid import uuid4, UUID

from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict
from typing_extensions import Annotated


class UserBase(BaseModel):
    username: str
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(min_length=8)
    pass


class UserPublic(BaseModel):
    id: int
    username: str
    image: str | None
    image_path: str

    model_config = ConfigDict(from_attributes=True)


class UserPrivate(UserPublic):
    email: EmailStr


class UserUpdate(BaseModel):
    username: Annotated[str | None, Field(default=None, min_length=1, max_length=42)]
    email: Annotated[EmailStr | None, Field(default=None, min_length=1, max_length=100)]


class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(max_length=120)


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)


