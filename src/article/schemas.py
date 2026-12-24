from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from src.user.schemas import UserPublic


class ArticleBase(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=100)]
    content: Annotated[str, Field(min_length=1, max_length=5000)]

    model_config = ConfigDict(from_attributes=True)


class ArticleCreate(ArticleBase):
    pass


class ArticleUpdate(BaseModel):
    title: Annotated[str | None, Field(default=None, min_length=1, max_length=100)]
    content: Annotated[str | None, Field(default=None, min_length=1, max_length=5000)]


class ArticleResponse(ArticleBase):
    id: int
    user_id: int
    date_posted: datetime
    views: int
    likes: int
    dislikes: int
    author: UserPublic


class PaginatedArticleResponse(BaseModel):
    articles: list[ArticleResponse]
    total: int
    skip: int
    limit: int
    has_more: bool


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=200)


class CommentUpdate(CommentCreate):
    pass


class CommentResponse(BaseModel):
    id: int
    content: str
    author_id: int
    date_posted: datetime
    author: UserPublic

    model_config = ConfigDict(from_attributes=True)


class PaginatedCommentResponse(BaseModel):
    comments: list[CommentResponse]
    total: int
    skip: int
    limit: int
    has_more: bool
