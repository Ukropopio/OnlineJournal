from collections.abc import Sequence
from typing import List, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status

from src.article import models
from src.article.models import ArticleEntity
from src.article.schemas import ArticleCreate


def get_articles(db: Session) -> Sequence[ArticleEntity]:
    result = db.execute(select(models.ArticleEntity))
    post = result.scalars().all()
    return post


def get_article(article_id: int, db: Session) -> ArticleEntity:
    result = db.execute(
        select(models.ArticleEntity).where(models.ArticleEntity.id == article_id)
    )
    post = result.scalars().first()
    return post


def create_article(article: ArticleCreate,db: Session) -> ArticleEntity:
    new_post = models.ArticleEntity(
        title=article.title,
        content=article.content,
        user_id=article.id,
    )
    db.add(new_post)
    db.commit()
    db.refresh(new_post)
    return new_post