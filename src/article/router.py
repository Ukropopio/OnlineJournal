import logging
from typing import List, Annotated
from contextlib import asynccontextmanager

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import Depends, APIRouter, HTTPException, status
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)

from src.article.schemas import ArticleResponse, ArticleCreate, ArticleUpdate
from src.auth.models import User
from src.database import DbSession
from src.article import service as article_service
from src.auth import service as user_service


logger = logging.getLogger(__name__)


UserNotFoundException = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

ArticleNotFoundException = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )


router = APIRouter(
    tags=["Crud operations with articles"]
)


@router.post("/api/articles",
            response_model = ArticleResponse,
            status_code = status.HTTP_201_CREATED,
            description="Create article",
)
async def create_article(article: ArticleCreate, db_session: DbSession):
    user = await user_service.get_user(user_id=article.user_id,db_session=db_session)
    if not user:
        raise UserNotFoundException

    post = await article_service.create_article(
        article=article,
        db_session=db_session,
    )
    return post


@router.get("/api/articles/{article_id}",
            response_model = ArticleResponse,
            description="Get article by id)",
            status_code = status.HTTP_200_OK,

)
async def get_article(article_id: int, db_session: DbSession):
    post = await article_service.get_article(
        article_id=article_id,
        db_session=db_session
    )
    if post:
        return post

    raise ArticleNotFoundException


@router.get("/api/articles",
            response_model = List[ArticleResponse],
            description="Get articles)",
            status_code = status.HTTP_200_OK,

)
async def get_articles(db_session: DbSession):
    posts = await article_service.get_articles(db_session=db_session)
    if posts:
        return posts

    raise ArticleNotFoundException


@router.put("/api/articles/{article_id}",
            response_model = ArticleResponse,
            description="Get article by id)",
            status_code = status.HTTP_200_OK,

)
async def update_article(
        article_id: int,
        new_article: ArticleUpdate,
        db_session: DbSession
):
    og_article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session,
    )
    if not og_article:
        raise ArticleNotFoundException

    if new_article.user_id != og_article.user_id:
        user = await user_service.get_user(
            user_id=new_article.user_id,
            db_session=db_session,
        )
        if not user:
            raise UserNotFoundException

    updated_article = await article_service.update_article(
        og_article=og_article,
        new_article=new_article,
        db_session=db_session,
    )
    return updated_article


@router.patch("/api/articles/{article_id}",
            response_model = ArticleResponse,
            description="Get article by id)",
            status_code = status.HTTP_200_OK,

)
async def partial_update_article(
        article_id: int,
        new_article: ArticleUpdate,
        db_session: DbSession
):
    og_article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session
    )
    if not og_article:
        raise ArticleNotFoundException


    updated_article = await article_service.update_article(
        og_article=og_article,
        new_article=new_article,
        db_session=db_session,
    )
    return updated_article


@router.delete("/api/articles/{article_id}",
            status_code = status.HTTP_204_NO_CONTENT,
            description="Delete article",
)
async def delete_article(article_id: int, db_session: DbSession):
    post = await article_service.get_article(article_id, db_session)
    if not post:
        raise ArticleNotFoundException

    await db_session.delete(post)
    await db_session.commit()

