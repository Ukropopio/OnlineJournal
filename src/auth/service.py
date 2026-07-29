from collections.abc import Sequence
#from typing import List

from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status

from src.auth.schemas import UserCreate
from src.article.models import ArticleEntity
from src.auth.models import UserEntity

NameTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )
EmailTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only one email per account",
        )


def create_user(user:UserCreate, db:Session) -> UserEntity:
    name_query = db.execute(
        select(UserEntity).where(UserEntity.username == user.username)
    )
    existing_name = name_query.scalars().first()

    if existing_name:
        raise NameTakenException

    email_query = db.execute(
        select(UserEntity).where(UserEntity.email == user.email)
    )
    existing_email = email_query.scalars().first()

    if existing_email:
        raise EmailTakenException

    new_user = UserEntity(
        username=user.username,
        email=user.email,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


"""
get_user() could be made into a decorator,but not sure if this is better/more readable

def get_user(id, db, func):
    def wrapper(*args, **kwargs):
        a = query(id, db)
        if a:
            return func(*args, **kwargs)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return wrapper    
"""


def get_user(user_id: int, db: Session) -> UserEntity:
    result = db.execute(select(UserEntity).where(
        UserEntity.id == user_id),
    )
    user = result.scalars().first()
    return user


def get_users(db: Session) -> Sequence[UserEntity]:
    result = db.execute(select(UserEntity))

    users = result.scalars().all()
    return users


def get_user_posts(user_id: int, db: Session)-> Sequence[ArticleEntity]:
    result = db.execute(select(ArticleEntity).where(
        ArticleEntity.user_id == user_id),
    )
    posts = result.scalars().all()

    return posts


def _hash_pwd() -> str:
    ...


def _verify_pwd() -> str:
    ...