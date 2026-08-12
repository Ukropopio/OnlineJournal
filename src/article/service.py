from collections.abc import Sequence
from typing import List, Tuple

from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select
from fastapi import HTTPException, status

from src.article import models
from src.article.models import Article
from src.article.schemas import ArticleCreate, ArticleUpdate


def get_articles(db_session) -> Sequence[Article]:
    result = db_session.execute(select(models.Article))
    post = result.scalars().all()
    return post


def get_article(article_id: int, db_session) -> Article:
    result = db_session.execute(
        select(Article)
        .options(selectinload(Article.author))
        .where(Article.id == article_id),
    )
    post = result.scalars().first()
    return post


def create_article(article: ArticleCreate,db_session) -> Article:
    new_post = models.Article(
        title=article.title,
        content=article.content,
        user_id=article.user_id,
    )
    db_session.add(new_post)
    db_session.commit()
    db_session.refresh(new_post)
    return new_post


def update_article(og_article: Article, new_article: ArticleUpdate, db_session):
    update_data = new_article.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(og_article, field, val)

    db_session.commit()
    db_session.refresh(og_article)

    return og_article