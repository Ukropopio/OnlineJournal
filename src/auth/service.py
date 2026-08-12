from collections.abc import Sequence
#from typing import List

from sqlalchemy.orm import Session
from sqlalchemy import func, select
from fastapi import HTTPException, status

from src.auth.schemas import UserCreate, UserUpdate
from src.article.models import Article
from src.auth.models import User


NameTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )
EmailTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only one email per account",
        )


def create_user(user:UserCreate, db:Session) -> User:
    name_query = db.execute(
        select(User).where(User.username == user.username)
    )
    existing_name = name_query.scalars().first()

    if existing_name:
        raise NameTakenException

    email_query = db.execute(
        select(User).where(User.email == user.email)
    )
    existing_email = email_query.scalars().first()

    if existing_email:
        raise EmailTakenException

    new_user = User(
        username=user.username,
        email=user.email,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


"""
get_user() decorator

def get_user(id, db, func):
    def wrapper(*args, **kwargs):
        a = query(id, db)
        if a:
            return func(*args, **kwargs)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return wrapper    
"""


def get_user(user_id: int, db: Session) -> User:
    result = db.execute(select(User).where(
        User.id == user_id),
    )
    user = result.scalars().first()
    return user


def get_users(db: Session) -> Sequence[User]:
    result = db.execute(select(User))

    users = result.scalars().all()
    return users


def get_user_posts(user_id: int, db: Session)-> Sequence[Article]:
    result = db.execute(select(Article).where(
        Article.user_id == user_id),
    )
    posts = result.scalars().all()

    return posts


def update_user(user: User, user_update: UserUpdate, db: Session) -> User:
    if user_update.username is not None and user_update.username != user.username:
        name_query = db.execute(
            select(User).where(User.username == user.username)
        )
        existing_name = name_query.scalars().first()

        if existing_name:
            raise NameTakenException

    if (
            user_update.email is not None
            and user_update.email != user.email
    ):
        result = db.execute(
            select(User).where(
                User.email == user_update.email,
            ),
        )
        existing_email = result.scalars().first()
        if existing_email:
            raise EmailTakenException

    if user_update.username is not None:
        user.username = user_update.username
    if user_update.email is not None:
        user.email = user_update.email.lower()

    db.commit()
    db.refresh(user)

    return user



def _hash_pwd() -> str:
    ...


def _verify_pwd() -> str:
    ...