from collections.abc import Sequence

from pydantic import EmailStr
#from typing import List

from sqlalchemy.orm import Session, selectinload
from sqlalchemy import func, select
from fastapi import HTTPException, status

from src.user.utils import hash_password
from src.user.schemas import UserCreate, UserUpdate
from src.article.models import Article
from src.user.models import User


NameTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )
EmailTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only one email per account",
        )


async def create_user(user:UserCreate, db_session) -> User:
    name_query = await db_session.execute(
        select(User).where(
            User.username.ilike(user.username)
        ),
    )
    existing_name = name_query.scalars().first()

    if existing_name:
        raise NameTakenException

    email_query = await db_session.execute(
        select(User).where(
            User.email.ilike(user.email))
    )
    existing_email = email_query.scalars().first()

    if existing_email:
        raise EmailTakenException

    new_user = User(
        username=user.username,
        email=user.email.lower(),
        password_hash=hash_password(user.password)
    )

    db_session.add(new_user)
    await db_session.commit()
    await db_session.refresh(new_user, attribute_names=["articles"])

    return new_user


"""
def get_user(id, db, func):
    def wrapper(*args, **kwargs):
        a = query(id, db)
        if a:
            return func(*args, **kwargs)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return wrapper    
"""


async def get_user(user_id: int, db_session) -> User:
    result = await db_session.execute(
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.articles)
        ),
)
    user = result.scalars().first()
    return user


async def get_by_email(user_email: EmailStr, db_session):
    # Look up user by email (case-insensitive)
    # Note: OAuth2PasswordRequestForm uses "username" field, but we treat it as email
    result = await db_session.execute(
        select(User)
        .where(User.email.ilike(user_email)
        ),
    )
    user = result.scalars().first()
    return user


async def get_users(db_session) -> Sequence[User]:
    result = await db_session.execute(
        select(User)
        .options(selectinload(User.articles)),
    )

    users = result.scalars().all()
    return users


async def get_user_articles(user_id: int, db_session)-> Sequence[Article]:
    result = await db_session.execute(
        select(Article)
        .options(selectinload(User.articles))
        .where(Article.user_id == user_id)
        .order_by(Article.date_posted.desc),
    )
    articles = result.scalars().all()

    return articles


async def update_user(user: User, user_update: UserUpdate, db_session) -> User:
    if (
            user_update.username is not None
            and user_update.username != user.username
    ):
        name_query = await db_session.execute(
            select(User).where(User.username.ilike(user.username))
        )
        existing_name = name_query.scalars().first()

        if existing_name:
            raise NameTakenException

    if (
            user_update.email is not None
            and user_update.email != user.email
    ):
        result = await db_session.execute(
            select(User).where(
                User.email.ilike(user_update.email),
            ),
        )
        existing_email = result.scalars().first()
        if existing_email:
            raise EmailTakenException

    if user_update.username is not None:
        user.username = user_update.username
    if user_update.email is not None:
        user.email = user_update.email.lower()

    await db_session.commit()
    await db_session.refresh(user)

    return user


