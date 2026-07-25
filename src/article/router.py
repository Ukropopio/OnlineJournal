import logging
from typing import List
from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException, status

from src.article.schemas import ArticleResponse, ArticleCreate

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/api/articles",
            response_model = ArticleResponse,
            status_code = status.HTTP_201_CREATED,
            description="Create article",
            tags=["Crud operations with articles"])
def create_articles():
    if not accounts:
        logger.error(f"No accounts found for service {service}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Articles not found")
    return accounts


@router.get("/api/articles", response_model = List[ArticleResponse],
            description="Gets list of articles(posts)",
            tags=["Crud operations with articles"])
def get_articles():
    if not accounts:
        logger.error(f"No accounts found for service {service}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Articles not found")
    return accounts


@router.get("/api/articles/{article_id}",
            response_model=ArticleResponse,
            description="Gets account by id",
            tags=["Crud operations with accounts"])
def get_account(account_id: UUID, service: AccountStorage = Depends(get_account_storage)):
    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return account


@router.put("/api/articles/{article_id}",
            response_model=ArticleResponse,
            description="Changes any field in account",
            tags=["Crud operations with accounts"])
def update_account(acc: Account,
                   account_id: UUID,
                   service: AccountStorage = Depends(get_account_storage)):

    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return service.update_account(account_id, acc)


@router.delete("/api/articles/{article_id}",
            response_model=bool,
            description="Deletes account from database",
            tags=["Crud operations with accounts"])
def delete_account():
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return service.delete_account(account_id)


"""@router.patch("/api/articles/{article_id}",
            response_model=ArticleResponse,
            description="Changes role on account",
            tags=["Crud operations with accounts"])
def update_role(acc: AccountOptional,
                account_id: UUID,
                service: AccountStorage = Depends(get_account_storage)):

    account = service.get_account(account_id)
    if not account:
        logger.error(f"User with id {account_id} not found")
        raise HTTPException(status_code=404, detail="Account not found")
    return service.update_account(account_id, acc)"""