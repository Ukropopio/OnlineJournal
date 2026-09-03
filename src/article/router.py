import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, status, Query

from src.article import service as article_service
from src.article.schemas import ArticleResponse, ArticleCreate, ArticleUpdate, PaginatedArticleResponse
from src.auth.service import CurrentUser
from src.config import settings
from src.database import DbSession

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

    return await article_service.get_articles(skip=skip, limit=limit, db_session=db_session)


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
        new_article: ArticleCreate,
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

    # #region agent log
    import json, time
    with open(r"c:\Users\Ukroppio\PycharmProjects\OnlineJournal\debug-1def58.log", "a", encoding="utf-8") as _f:
        _f.write(json.dumps({"sessionId": "1def58", "runId": "post-fix", "hypothesisId": "B", "location": "src/article/router.py:update_post_full", "message": "PUT replacement fields", "data": {"title_is_none": new_article.title is None, "content_is_none": new_article.content is None, "title_len": len(new_article.title), "content_len": len(new_article.content)}, "timestamp": int(time.time() * 1000)}) + "\n")
    # #endregion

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

