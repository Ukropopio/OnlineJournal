import logging
from typing import List, Annotated
#from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException, status
from sqlalchemy.orm import Session

from src.article.router import UserNotFoundException
from src.database import DbSession
from src.article.schemas import ArticleResponse
from src.auth.schemas import UserResponse, UserCreate, UserUpdate
from src.database import get_db, Base, engine
from src.auth import models
from src.auth import service


logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Crud operations with users"]
)

@router.post("/api/users",
            response_model = UserResponse,
            status_code = status.HTTP_201_CREATED,
            description="Create user",
)
def create_user(user: UserCreate,db_session: DbSession):
    new_user = service.create_user(user=user, db=db_session)
    if new_user:
        return new_user

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Internal server error")


@router.get("/api/users/{user_id}",
            response_model=UserResponse,
            status_code=status.HTTP_200_OK,
            description="Get user by id",
)
def get_user(user_id: int, db_session: DbSession):
    user = service.get_user(user_id=user_id, db=db_session)
    if user:
        return user

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@router.get("/api/users/{user_id}/posts",
            response_model=list[ArticleResponse],
            status_code=status.HTTP_200_OK,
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


@router.patch("/api/users/{user_id}",
            response_model=UserResponse,
            status_code=status.HTTP_200_OK,

)
def update_user(user_id: int, user_data: UserUpdate, db_session: DbSession):
    user = service.get_user(user_id=user_id, db=db_session)
    if not user:
        raise UserNotFoundException

    updated_user = service.update_user(
        user=user,
        user_update=user_data,
        db=db_session,
    )

    return updated_user


@router.delete("/api/users/{user_id}",
            status_code=status.HTTP_204_NO_CONTENT,
            description="Get user by id",
)
def delete_user(user_id: int, db_session: DbSession):
    user = service.get_user(user_id=user_id, db=db_session)
    if not user:
        raise UserNotFoundException

    db_session.delete(user)
    db_session.commit()