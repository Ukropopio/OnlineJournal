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
    id: Annotated[UUID, Field(default_factory=uuid4)]
    image_file: str | None
    image_path: str

    model_config = ConfigDict(from_attributes=True)

