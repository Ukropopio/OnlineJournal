import logging
from typing import List, Annotated
#from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from src.article.router import UserNotFoundException
from src.auth.schemas import Token
from src.database import DbSession
from src.article.schemas import ArticleResponse
from src.user.schemas import UserPublic, UserCreate, UserUpdate, UserPrivate
from src.database import get_db, Base, engine
from src.user import models
from src.user import service


logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "",
    response_model = UserPrivate,
    status_code = status.HTTP_201_CREATED,
    description="Create user",
)
async def create_user(user: UserCreate,db_session: DbSession):
    new_user = await service.create_user(user=user, db_session=db_session)
    if new_user:
        return new_user

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Internal server error")


@router.get(
    "/{user_id}",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
    description="Get user by id",
)
async def get_user(user_id: int, db_session: DbSession):
    user = await service.get_user(user_id=user_id, db_session=db_session)
    if user:
        return user

    raise UserNotFoundException

@router.get(
    "/{user_id}/posts",
    response_model=list[ArticleResponse],
    status_code=status.HTTP_200_OK,
)
async def get_user_posts(user_id: int, db_session: DbSession):
    user = await service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    posts = await service.get_user_posts(user_id=user_id, db_session=db_session)
    if not posts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User has no posts",
        )

    return posts


@router.patch(
    "/{user_id}",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
)
async def update_user(user_id: int, user_data: UserUpdate, db_session: DbSession):
    user = await service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    updated_user = await service.update_user(
        user=user,
        user_update=user_data,
        db_session=db_session,
    )

    return updated_user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Get user by id",
)
async def delete_user(user_id: int, db_session: DbSession):
    user = await service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    await db_session.delete(user)
    await db_session.commit()