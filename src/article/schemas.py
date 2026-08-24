from datetime import datetime
from typing_extensions import Annotated

from pydantic import BaseModel, Field, ConfigDict

from src.user.schemas import UserPublic



class ArticleBase(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=100)]
    content: Annotated[str, Field(min_length=1, max_length=500)]

    model_config = ConfigDict(from_attributes = True)


class ArticleCreate(ArticleBase):
    pass


class ArticleUpdate(BaseModel):
    title: Annotated[str | None, Field(default=None, min_length=1, max_length=100)]
    content: Annotated[str | None, Field(default=None, min_length=1, max_length=5000)]


class ArticleResponse(ArticleBase):
    id: int
    user_id: int
    date_posted: datetime
    author: UserPublic


class PaginatedArticleResponse(BaseModel):
    articles: list[ArticleResponse]
    total: int
    skip: int
    limit: int
    has_more: bool