from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4
from typing_extensions import Annotated

from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict

from src.auth.schemas import UserResponse



class ArticleBase(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=100)]
    content: Annotated[str, Field(min_length=1, max_length=500)]

    model_config = ConfigDict(from_attributes = True)


class ArticleCreate(ArticleBase):
    user_id: int


class ArticleUpdate(BaseModel):
    title: Annotated[str | None, Field(default=None, min_length=1, max_length=100)]
    content: Annotated[str | None, Field(default=None, min_length=1, max_length=5000)]


class ArticleResponse(ArticleBase):
    id: int
    user_id: int
    date_posted: datetime
    author: UserResponse