import logging
from typing import List, Annotated
#from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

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
def create_user(user: UserCreate,db: DbSession):
    name_query = db.execute(
        select(models.UserEntity).where(models.UserEntity.username == user.username)
    )
    existing_name = name_query.scalars().first()

    if existing_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )

    email_query = db.execute(
        select(models.UserEntity).where(models.UserEntity.email == user.email)
    )
    existing_email = email_query.scalars().first()

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only one email per account",
        )

    new_user = service.create_user(user)

    db.add(new_user)
    db.commit()
    db.refresh(new_user)


@router.get("/api/users/{user_id}",
            response_model=UserResponse,
)
def get_user(user_id: int, db: DbSession):
    result = db.execute(select(models.UserEntity).where(models.UserEntity.id == user_id),
    )
    user = result.scalars().first()

    if user:
        return user

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@router.get("/api/users/{user_id}/posts",
            response_model=list[ArticleResponse],
)
def get_user(user_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(models.UserEntity).where(models.UserEntity.id == user_id),
    )
    user = result.scalars().first()

    if user:
        return user

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")