from collections.abc import Sequence
from typing import List, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status

from src.article import models
from src.article.models import Article
from src.article.schemas import ArticleCreate


def get_articles(db: Session) -> Sequence[Article]:
    result = db.execute(select(models.Article))
    post = result.scalars().all()
    return post


def get_article(article_id: int, db: Session) -> Article:
    result = db.execute(
        select(models.Article).where(models.Article.id == article_id)
    )
    post = result.scalars().first()
    return post


def create_article(article: ArticleCreate,db: Session) -> Article:
    new_post = models.Article(
        title=article.title,
        content=article.content,
        user_id=article.id,
    )
    db.add(new_post)
    db.commit()
    db.refresh(new_post)
    return new_post