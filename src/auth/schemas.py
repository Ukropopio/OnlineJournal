from fastapi import HTTPException, status
from typing import Optional
from uuid import uuid4, UUID

from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict
from typing_extensions import Annotated


class UserBase(BaseModel):
    username: str
    email: EmailStr
    #locked: bool

    model_config = ConfigDict(from_attributes = True)


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: Annotated[UUID, Field(default_factory=uuid4)]
    image_file: str | None
    image_path: str


    """@property
    def full_name(self) -> str:
        return f"{self.name} {self.surname}"""

    model_config = ConfigDict(from_attributes=True)

