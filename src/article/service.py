from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import selectinload

from src.article import models
from src.article.models import Article, ArticleVote, Comment
from src.article.schemas import (
    ArticleCreate,
    ArticleResponse,
    ArticleUpdate,
    CommentCreate,
    CommentResponse,
    PaginatedArticleResponse,
    PaginatedCommentResponse,
)
from src.user.models import User


async def create_article(
    article: ArticleCreate, curr_user: User, db_session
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


async def get_articles(skip: int, limit: int, db_session) -> PaginatedArticleResponse:
    count_result = await db_session.execute(select(func.count()).select_from(Article))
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


async def get_article(article_id: int, db_session, count_view: bool = False) -> Article:
    if count_view:
        await db_session.execute(
            update(Article)
            .where(Article.id == article_id)
            .values(views=Article.views + 1)
        )
        await db_session.commit()

    result = await db_session.execute(
        select(Article)
        .options(selectinload(Article.author))
        .where(Article.id == article_id),
    )
    article = result.scalars().first()
    return article


async def partial_update_article(
    og_article: Article, new_article: ArticleUpdate, db_session
):
    update_data = new_article.model_dump(exclude_unset=True)
    for field, val in update_data.items():
        setattr(og_article, field, val)

    await db_session.commit()
    await db_session.refresh(og_article, attribute_names=["author"])

    return og_article


async def get_comments(
    article_id: int, skip: int, limit: int, db_session
) -> PaginatedCommentResponse:
    count_result = await db_session.execute(
        select(func.count())
        .select_from(Comment)
        .where(Comment.article_id == article_id)
    )
    total = count_result.scalar() or 0

    result = await db_session.execute(
        select(Comment)
        .options(selectinload(Comment.author))
        .where(Comment.article_id == article_id)
        .order_by(Comment.date_posted.desc())
        .offset(skip)
        .limit(limit),
    )

    comments = result.scalars().all()

    has_more = skip + len(comments) < total

    return PaginatedCommentResponse(
        comments=[CommentResponse.model_validate(comment) for comment in comments],
        total=total,
        skip=skip,
        limit=limit,
        has_more=has_more,
    )


async def get_comment(comment_id: int, db_session) -> Comment | None:
    result = await db_session.execute(select(Comment).where(Comment.id == comment_id))

    comment = result.scalars().first()
    return comment


async def create_comment(
    article_id: int, comment: CommentCreate, curr_user: User, db_session
) -> Comment:
    new_comment = Comment(
        content=comment.content,
        article_id=article_id,
        author_id=curr_user.id,
    )

    db_session.add(new_comment)
    await db_session.commit()
    await db_session.refresh(new_comment, attribute_names=["author"])
    return new_comment


async def set_vote(article_id: int, user_id: int, value: int, db_session):
    found = await db_session.scalar(
        select(Article.id).where(Article.id == article_id).with_for_update()
    )
    if found is None:
        return None

    await db_session.execute(
        insert(ArticleVote)
        .values(user_id=user_id, article_id=article_id, value=value)
        .on_conflict_do_update(
            index_elements=[ArticleVote.user_id, ArticleVote.article_id],
            set_={"value": value},
        )
    )

    def count(vote: int):
        return (
            select(func.count())
            .select_from(ArticleVote)
            .where(ArticleVote.article_id == article_id, ArticleVote.value == vote)
            .scalar_subquery()
        )

    await db_session.execute(
        update(Article)
        .where(Article.id == article_id)
        .values(likes=count(1), dislikes=count(-1))
        .execution_options(synchronize_session=False)
    )
    await db_session.commit()

    result = await db_session.execute(
        select(Article)
        .options(selectinload(Article.author))
        .where(Article.id == article_id)
        .execution_options(populate_existing=True)
    )
    return result.scalars().one()
