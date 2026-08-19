from collections.abc import Sequence
from typing import List, Tuple

from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select
from fastapi import HTTPException, status

from src.article import models
from src.article.models import Article
from src.article.schemas import ArticleCreate, ArticleUpdate


async def get_articles(db_session) -> Sequence[Article]:
    result = await db_session.execute(
        select(models.Article)
        .options(selectinload(Article.author)),
    )
    article = result.scalars().all()
    return article


async def get_article(article_id: int, db_session) -> Article:
    result = await db_session.execute(
        select(Article)
        .options(selectinload(Article.author))
        .where(Article.id == article_id),
    )
    article = result.scalars().first()
    return article


async def create_article(article: ArticleCreate,db_session) -> Article:
    new_article = models.Article(
        title=article.title,
        content=article.content,
        user_id=article.user_id,
    )
    db_session.add(new_article)
    await db_session.commit()
    await db_session.refresh(new_article, attribute_names=["author"])
    return new_article


async def update_article(og_article: Article, new_article: ArticleUpdate, db_session):
    update_data = new_article.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(og_article, field, val)

    await db_session.commit()
    await db_session.refresh(new_article, attribute_names=["author"])

    return og_article