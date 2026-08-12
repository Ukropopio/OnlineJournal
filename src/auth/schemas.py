from fastapi import HTTPException, status
from typing import Optional
from uuid import uuid4, UUID

from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict
from typing_extensions import Annotated


class UserBase(BaseModel):
    username: str
    email: EmailStr

    model_config = ConfigDict(from_attributes = True)


class UserCreate(UserBase):
    pass


class UserResponse(UserBase):
    id: int
    image: str | None
    image_path: str


class UserUpdate(BaseModel):
    username: Annotated[str | None, Field(default=None, min_length=1, max_length=42)]
    email: Annotated[EmailStr | None, Field(default=None, min_length=1, max_length=100)]
    image: Annotated[str | None, Field(default=None, min_length=1, max_length=100)]

