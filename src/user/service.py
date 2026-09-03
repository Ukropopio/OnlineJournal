from collections.abc import Sequence
from datetime import datetime, UTC, timedelta

from PIL import UnidentifiedImageError
from botocore.exceptions import ClientError
from fastapi import HTTPException, status, UploadFile
from pydantic import EmailStr
from sqlalchemy import select, func, delete as sql_delete
from sqlalchemy.orm import selectinload
from starlette.concurrency import run_in_threadpool

from src.article.models import Article
from src.article.schemas import PaginatedArticleResponse, ArticleResponse
from src.auth.service import hash_password, generate_reset_token, hash_reset_token
from src.user.config import settings as user_settings, settings
from src.user.models import User, PasswordResetToken
from src.user.schemas import UserCreate, UserUpdate
from src.user.utils import process_profile_image, delete_profile_image, send_password_reset_email, upload_profile_image

NameTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )
EmailTakenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only one email per account",
        )
InvalidResetTokenException = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )


async def create_user(user:UserCreate, db_session) -> User:
    """Creates a new user"""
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

    password = await hash_password(user.password)
    new_user = User(
        username = user.username,
        email = user.email.lower(),
        password_hashed = password
    )
    # #region agent log
    import json, time
    with open(r"c:\Users\Ukroppio\PycharmProjects\OnlineJournal\debug-1def58.log", "a", encoding="utf-8") as _f:
        _f.write(json.dumps({"sessionId": "1def58", "runId": "post-fix", "hypothesisId": "E", "location": "src/user/service.py:create_user", "message": "stored email case", "data": {"stored_email": new_user.email, "is_lower": new_user.email == new_user.email.lower()}, "timestamp": int(time.time() * 1000)}) + "\n")
    # #endregion

    db_session.add(new_user)
    await db_session.commit()
    # refreshing attributes for eager loading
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
    """Look up user by email (case-insensitive)"""
    # Note: OAuth2PasswordRequestForm uses "username" field, but we treat it as email
    result = await db_session.execute(
        select(User)
        .where(User.email.ilike(user_email)
        ),
    )
    user = result.scalars().first()
    return user


async def get_users(db_session) -> Sequence[User]:
    """Returns all users from db"""
    result = await db_session.execute(
        select(User)
        .options(selectinload(User.articles)),
    )

    users = result.scalars().all()
    return users


# TODO: For future, make an implementation using cursor and test
async def get_user_articles(
        user_id: int,
        skip: int,
        limit,
        db_session
) -> PaginatedArticleResponse:
    """Returns user's articles in descending order"""
    count_result = await db_session.execute(
        select(func.count())
        .select_from(Article)
        .where(Article.user_id == user_id)
    )
    total = count_result.scalar() or 0

    result = await db_session.execute(
        select(Article)
        .options(selectinload(Article.author))
        .where(Article.user_id == user_id)
        .order_by(Article.date_posted.desc())
        .offset(skip)
        .limit(limit),
    )
    articles = result.scalars().all()

    has_more = skip + len(articles) < total

    return PaginatedArticleResponse(
        articles=[ArticleResponse.model_validate(article) for article in articles],
        total=total,
        skip=skip,
        limit=limit,
        has_more=has_more,
    )


async def update_user(user: User, user_update: UserUpdate, db_session) -> User:
    """Updates user with given data"""
    if (
            user_update.username is not None
            and user_update.username != user.username
    ):
        name_query = await db_session.execute(
            select(User).where(User.username.ilike(user_update.username))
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


async def upload_profile_picture(
    file: UploadFile,
    current_user,
    db_session,
):
    """Updates user's profile picture"""
    content = await file.read()

    if len(content) > user_settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size is {user_settings.max_upload_size_bytes // (1024 * 1024)}MB",
        )

    try:
        processed_bytes, new_filename = await run_in_threadpool(
            process_profile_image,
            content
        )
    except UnidentifiedImageError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file. Please upload a valid image (JPEG, PNG, GIF, WebP).",
        ) from err

    try:
        await upload_profile_image(processed_bytes, new_filename)
    except ClientError as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload image. Please try again.",
        ) from err

    old_filename = current_user.image

    current_user.image = new_filename
    await db_session.commit()
    await db_session.refresh(current_user)

    if old_filename:
        await delete_profile_image(old_filename)

    return current_user


async def delete_user_picture(
    current_user,
    db_session,
):
    """Deletes user's profile picture"""
    old_filename = current_user.image

    if old_filename is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile picture to delete",
        )

    # Changes to default value
    current_user.image = None
    await db_session.commit()
    await db_session.refresh(current_user)

    await delete_profile_image(old_filename)

    return current_user


async def restore_password(user: User, db_session, background_tasks):
    await db_session.execute(
        sql_delete(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
        ),
    )

    token = generate_reset_token()
    token_hash = hash_reset_token(token)
    expires_at = datetime.now(UTC) + timedelta(
        minutes=settings.reset_token_expire_minutes,
    )

    reset_token = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db_session.add(reset_token)
    await db_session.commit()

    background_tasks.add_task(
        send_password_reset_email,
        to_email=user.email,
        username=user.username,
        token=token,
    )


async def reset_password(request_data,db_session):
    token_hash = hash_reset_token(request_data.token)

    result = await db_session.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
        ),
    )
    reset_token = result.scalars().first()

    if not reset_token:
        raise InvalidResetTokenException

    if reset_token.expires_at < datetime.now(UTC):
        await db_session.delete(reset_token)
        await db_session.commit()
        raise InvalidResetTokenException

    result = await db_session.execute(
        select(User).where(User.id == reset_token.user_id),
    )
    user = result.scalars().first()

    if not user:
        raise InvalidResetTokenException

    user.password_hashed = await hash_password(request_data.new_password)

    await db_session.execute(
        sql_delete(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
        ),
    )

    await db_session.commit()