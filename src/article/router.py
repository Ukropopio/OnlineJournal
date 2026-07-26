import logging
from typing import List, Annotated
from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from src.article.schemas import ArticleResponse, ArticleCreate
from src.database import get_db, Base, engine
from src.article import models

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Crud operations with articles"]
)

@router.post("/api/articles",
            response_model = ArticleResponse,
            status_code = status.HTTP_201_CREATED,
            description="Create article",
)
def create_articles(post: ArticleCreate,db: Annotated[Session, Depends(get_db)]):
    result = db.execute(
        select(models.ArticleEntity).where(models.ArticleEntity.id == post.id)
    )


@router.get("/api/articles",
            response_model = List[ArticleResponse],
            description="Gets list of articles(posts)",
)
def get_articles(db: Annotated[Session, Depends(get_db)]):
    ...


@router.get("/api/articles/{article_id}",
            response_model=ArticleResponse,
            description="Gets account by id",
)
def get_account(id: int, db: Annotated[Session, Depends(get_db)]):
    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return account


