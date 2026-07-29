import logging
from typing import List, Annotated

from sqlalchemy import select
from fastapi import Depends, APIRouter, HTTPException, status

from src.article.schemas import ArticleResponse, ArticleCreate
from src.auth.models import UserEntity
from src.database import DbSession
from src.article import service


logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Crud operations with articles"]
)


@router.post("/api/articles",
            response_model = ArticleResponse,
            status_code = status.HTTP_201_CREATED,
            description="Create article",
)
def create_article(article: ArticleCreate, db_session: DbSession):
    result = db_session.execute(select(UserEntity).where(
        UserEntity.id == article.user_id),
    )
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    post = service.create_article(article=article,db=db_session)
    return post


@router.get("/api/articles/{article_id}",
            response_model = ArticleResponse,
            description="Get article by id)",
            status_code = status.HTTP_200_OK,

)
def get_article(article_id: int, db_session: DbSession):
    post = service.get_article(article_id=article_id, db=db_session)
    if post:
        return post

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Article not found"
    )


@router.get("/api/articles",
            response_model = ArticleResponse,
            description="Get articles)",
            status_code = status.HTTP_200_OK,

)
def get_articles(db_session: DbSession):
    posts = service.get_articles(db=db_session)
    if posts:
        return posts

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Articles not found"
    )
