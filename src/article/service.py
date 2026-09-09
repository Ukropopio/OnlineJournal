from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from src.article import models
from src.article.models import Article
from src.article.schemas import ArticleCreate, ArticleUpdate, PaginatedArticleResponse, ArticleResponse
from src.user.models import User


async def create_article(
        article: ArticleCreate,
        curr_user: User,
        db_session
) -> Article:
    new_article = models.Article(
        title=article.title,
        content=article.content,
        user_id=curr_user.id,
    )
    db_session.add(new_article)
    await db_session.commit()
    await db_session.refresh(new_article, attribute_names=["author"])
    return new_article

# TODO: For future, make an implementation using cursor and test
# Also fastapi-pagination exists though
async def get_articles(skip: int, limit: int, db_session) -> PaginatedArticleResponse:
    count_result = await db_session.execute(
        select(func.count())
        .select_from(Article)
    )
    total = count_result.scalar() or 0

    result = await db_session.execute(
        select(models.Article)
        .options(selectinload(Article.author))
        .order_by(Article.date_posted.desc())
        .offset(skip)
        .limit(limit),
    )

    articles = result.scalars().all()

    has_more = skip + len(articles) < total

    return PaginatedArticleResponse(
        articles=[ArticleResponse.model_validate(article) for article in articles],
        total=total,
        skip=skip,
        limit=limit,
        has_more=has_more,
    )


async def get_article(article_id: int, db_session) -> Article:
    result = await db_session.execute(
        select(Article)
        .options(selectinload(Article.author))
        .where(Article.id == article_id),
    )
    article = result.scalars().first()
    return article


async def partial_update_article(og_article: Article, new_article: ArticleUpdate, db_session):
    update_data = new_article.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(og_article, field, val)

    await db_session.commit()
    await db_session.refresh(og_article, attribute_names=["author"])

    return og_article