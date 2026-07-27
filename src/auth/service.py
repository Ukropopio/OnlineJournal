from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status

from schemas import UserCreate
import models
from src.auth.models import UserEntity


def create_user(user:UserCreate, db:Session) -> UserEntity:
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

    new_user = models.UserEntity(
        username=user.username,
        email=user.email,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


"""
get_user() could be made into a decorator,but not sure if this is better/more readable
(Code snippet below is a draft)

def get_user(func):
    def wrapper(*args, **kwargs):
        a = query
        if a:
            return func(*args, **kwargs)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return wrapper    
"""


def get_user(user_id: int, db: Session) -> UserEntity:
    result = db.execute(select(models.UserEntity).where(models.UserEntity.id == user_id),
    )
    user = result.scalars().first()

    return user


def get_user_posts(user_id: int, db: Session):
    result = db.execute(select(models.UserEntity).where(models.ArticleEntity.user_id == user_id))
    posts = result.scalars().all()

    return posts


def _hash_pwd() -> str:
    ...


def _verify_pwd() -> str:
    ...