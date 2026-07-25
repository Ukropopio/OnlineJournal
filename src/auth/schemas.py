from fastapi import HTTPException, status
from typing import Optional
from uuid import uuid4, UUID

from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict
from typing_extensions import Annotated


class UserBase(BaseModel):
    id: int
    email: EmailStr
    password: str
    locked: bool

    model_config = ConfigDict(from_attributes = True)


class UserCreate(BaseModel):
    name: str
    surname: str
    password: str
    email: EmailStr

    @property
    def full_name(self) -> str:
        return f"{self.name} {self.surname}"


class UserResponse(UserBase):
    id: Annotated[UUID, Field(default_factory=uuid4)]
    posted_at: str

    model_config = ConfigDict(from_attributes=True)

