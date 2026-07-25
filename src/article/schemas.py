from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict
from typing_extensions import Annotated


class ArticleBase(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=100)]
    content: Annotated[str, Field(min_length=1, max_length=500)]
    author: str

    model_config = ConfigDict(from_attributes = True)


class ArticleCreate(ArticleBase):
    ...

class ArticleResponse(ArticleBase):
    id: Annotated[UUID, Field(default_factory=uuid4)]
    posted_at: str