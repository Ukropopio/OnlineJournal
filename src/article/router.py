import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import update

from src.article import service as article_service
from src.article.models import Article
from src.article.schemas import (
    ArticleCreate,
    ArticleResponse,
    ArticleUpdate,
    CommentCreate,
    CommentResponse,
    PaginatedArticleResponse,
    PaginatedCommentResponse,
)
from src.auth.service import CurrentUser
from src.config import settings
from src.database import DbSession

logger = logging.getLogger(__name__)


UserNotFoundException = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
)

ArticleNotFoundException = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND, detail="Article not found"
)

CommentNotFoundException = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
)


router = APIRouter()


@router.post(
    "",
    response_model=ArticleResponse,
    status_code=status.HTTP_201_CREATED,
    description="Create article",
)
async def create_article(
    article: ArticleCreate,
    curr_user: CurrentUser,
    db_session: DbSession,
):
    article = await article_service.create_article(
        article=article,
        curr_user=curr_user,
        db_session=db_session,
    )
    return article


@router.get(
    "",
    response_model=PaginatedArticleResponse,
    description="Get articles)",
    status_code=status.HTTP_200_OK,
)
async def get_articles(
    db_session: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = settings.articles_per_page,
):

    return await article_service.get_articles(
        skip=skip, limit=limit, db_session=db_session
    )


@router.get(
    "/{article_id}",
    response_model=ArticleResponse,
    description="Get article by id)",
    status_code=status.HTTP_200_OK,
)
async def get_article(article_id: int, db_session: DbSession):
    article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session,
        count_view=True,
    )
    if not article:
        raise ArticleNotFoundException

    return article


@router.put(
    "/{article_id}",
    response_model=ArticleResponse,
    description="Get article by id)",
    status_code=status.HTTP_200_OK,
)
async def update_post_full(
    article_id: int,
    new_article: ArticleCreate,
    curr_user: CurrentUser,
    db_session: DbSession,
):
    og_article = await article_service.get_article(
        article_id=article_id, db_session=db_session
    )
    if not og_article:
        raise ArticleNotFoundException

    if og_article.user_id != curr_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update the article",
        )

    og_article.title = new_article.title
    og_article.content = new_article.content

    await db_session.commit()
    await db_session.refresh(og_article, attribute_names=["author"])
    return og_article


@router.patch(
    "/{article_id}",
    response_model=ArticleResponse,
    description="Get article by id)",
    status_code=status.HTTP_200_OK,
)
async def update_post_partial(
    article_id: int,
    new_article: ArticleUpdate,
    curr_user: CurrentUser,
    db_session: DbSession,
):
    og_article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session,
    )
    if not og_article:
        raise ArticleNotFoundException

    if og_article.user_id != curr_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update the article",
        )

    updated_article = await article_service.partial_update_article(
        og_article=og_article,
        new_article=new_article,
        db_session=db_session,
    )
    return updated_article


@router.delete(
    "/{article_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Delete article",
)
async def delete_article(
    article_id: int, curr_user: CurrentUser, db_session: DbSession
):
    article = await article_service.get_article(article_id, db_session)
    if not article:
        raise ArticleNotFoundException

    if article.user_id != curr_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update the article",
        )

    await db_session.delete(article)
    await db_session.commit()


@router.get(
    "/{article_id}/likes",
    response_model=ArticleResponse,
    description="Like article",
    status_code=status.HTTP_200_OK,
)
async def like_article(article_id: int, db_session: DbSession):
    article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session,
    )
    if not article:
        raise ArticleNotFoundException

    await db_session.execute(
        update(Article).where(Article.id == article_id).values(likes=Article.likes + 1)
    )
    await db_session.commit()

    return article


@router.get(
    "/{article_id}/dislikes",
    response_model=ArticleResponse,
    description="Dislike article",
    status_code=status.HTTP_200_OK,
)
async def dislike_article(article_id: int, db_session: DbSession):
    article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session,
    )
    if not article:
        raise ArticleNotFoundException

    await db_session.execute(
        update(Article)
        .where(Article.id == article_id)
        .values(dislikes=Article.dislikes + 1)
    )
    await db_session.commit()

    return article


@router.get(
    "/{article_id}/comments",
    response_model=PaginatedCommentResponse,
    description="Get article comments",
    status_code=status.HTTP_200_OK,
)
async def get_comments(
    article_id: int,
    db_session: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = settings.comments_per_page,
):
    article = await article_service.get_article(
        article_id=article_id, db_session=db_session
    )
    if not article:
        raise ArticleNotFoundException

    return await article_service.get_comments(
        article_id=article_id, skip=skip, limit=limit, db_session=db_session
    )


@router.post(
    "/{article_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    description="Create comment",
)
async def create_comment(
    article_id: int,
    comment: CommentCreate,
    curr_user: CurrentUser,
    db_session: DbSession,
):
    article = await article_service.get_article(
        article_id=article_id, db_session=db_session
    )
    if not article:
        raise ArticleNotFoundException

    return await article_service.create_comment(
        article_id=article_id,
        comment=comment,
        curr_user=curr_user,
        db_session=db_session,
    )


@router.delete(
    "/{article_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Delete comment",
)
async def delete_comment(
    article_id: int,
    comment_id: int,
    curr_user: CurrentUser,
    db_session: DbSession,
):
    comment = await article_service.get_comment(
        comment_id=comment_id, db_session=db_session
    )
    if not comment or comment.article_id != article_id:
        raise CommentNotFoundException

    if comment.author_id != curr_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete the comment",
        )

    await db_session.delete(comment)
    await db_session.commit()


async def _vote(article_id: int, user_id: int, value: int, db_session):
    article = await article_service.set_vote(article_id, user_id, value, db_session)
    if not article:
        raise ArticleNotFoundException
    return article


@router.post("/{article_id}/likes", response_model=ArticleResponse)
async def like_article(article_id: int, curr_user: CurrentUser, db_session: DbSession):
    return await _vote(article_id, curr_user.id, 1, db_session)


@router.post("/{article_id}/dislikes", response_model=ArticleResponse)
async def dislike_article(
    article_id: int, curr_user: CurrentUser, db_session: DbSession
):
    return await _vote(article_id, curr_user.id, -1, db_session)