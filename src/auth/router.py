import logging
from typing import List, Annotated
#from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException, status
from sqlalchemy.orm import Session

from src.database import DbSession
from src.article.schemas import ArticleResponse
from src.auth.schemas import UserResponse, UserCreate
from src.database import get_db, Base, engine
from src.auth import models
from src.auth import service


logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/api/users",
            response_model = UserResponse,
            status_code = status.HTTP_201_CREATED,
            description="Create user",
)
def create_user(user: UserCreate,db_session: DbSession):
    new_user = service.create_user(user=user, db=db_session)
    if new_user:
        return new_user

    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/api/users/{user_id}",
            response_model=UserResponse,
)
def get_user(user_id: int, db_session: DbSession):
    user = service.get_user(user_id=user_id, db=db_session)
    if user:
        return user

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@router.get("/api/users/{user_id}/posts",
            response_model=list[ArticleResponse],
)
def get_user_posts(user_id: int, db_session: DbSession):
    user = service.get_user(user_id=user_id, db=db_session)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    posts = service.get_user_posts(user_id=user_id, db=db_session)
    if not posts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User has no posts",
        )
    return posts


