import logging
from typing import List, Annotated

from fastapi import APIRouter, HTTPException, status, Query

from src.article.schemas import ArticleResponse, ArticleCreate, ArticleUpdate, PaginatedArticleResponse
from src.auth.service import CurrentUser
from src.config import settings
from src.database import DbSession
from src.article import service as article_service


logger = logging.getLogger(__name__)


UserNotFoundException = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

ArticleNotFoundException = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )


router = APIRouter()


@router.post("",
            response_model = ArticleResponse,
            status_code = status.HTTP_201_CREATED,
            description="Create article",
)
async def create_article(article: ArticleCreate,curr_user: CurrentUser, db_session: DbSession):
    article = await article_service.create_article(
        article=article,
        curr_user=curr_user,
        db_session=db_session,
    )
    return article


@router.get(
    "",
    response_model = PaginatedArticleResponse,
    description="Get articles)",
    status_code = status.HTTP_200_OK,
)
async def get_articles(
        db_session: DbSession,
        skip: Annotated[int,Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=100)] = settings.articles_per_page,
):

    articles = await article_service.get_articles(skip=skip, limit=limit, db_session=db_session)
    if not articles:
        raise ArticleNotFoundException

    return articles


@router.get("/{article_id}",
            response_model = ArticleResponse,
            description="Get article by id)",
            status_code = status.HTTP_200_OK,

)
async def get_article(article_id: int, db_session: DbSession):
    article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session
    )
    if not article:
        raise ArticleNotFoundException

    return article


@router.put("/{article_id}",
            response_model = ArticleResponse,
            description="Get article by id)",
            status_code = status.HTTP_200_OK,

)
async def update_post_full(
        article_id: int,
        new_article: ArticleUpdate,
        curr_user: CurrentUser,
        db_session: DbSession
):
    og_article = await article_service.get_article(
        article_id=article_id,
        db_session=db_session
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

@router.patch("/{article_id}",
            response_model = ArticleResponse,
            description="Get article by id)",
            status_code = status.HTTP_200_OK,

)
async def update_post_partial(
        article_id: int,
        new_article: ArticleUpdate,
        curr_user: CurrentUser,
        db_session: DbSession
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


@router.delete("/{article_id}",
            status_code = status.HTTP_204_NO_CONTENT,
            description="Delete article",
)
async def delete_article(article_id: int, curr_user: CurrentUser, db_session: DbSession):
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

