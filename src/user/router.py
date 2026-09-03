import json
import logging
import time
from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    status,
    UploadFile,
    BackgroundTasks,
    Query,
)
from sqlalchemy import delete as sql_delete

from src.article.router import UserNotFoundException
from src.article.schemas import PaginatedArticleResponse
from src.auth import service as auth_service
from src.auth.service import CurrentUser
from src.config import settings
from src.database import DbSession
from src.user import service as user_service
from src.user.models import PasswordResetToken
from src.user.schemas import (
    UserPublic,
    UserCreate,
    UserUpdate,
    UserPrivate,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ChangePasswordRequest
)
from src.user.utils import (
    delete_profile_image
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "",
    response_model = UserPrivate,
    status_code = status.HTTP_201_CREATED,
    description="Create user",
)
async def create_user(user: UserCreate,db_session: DbSession):
    new_user = await user_service.create_user(user=user, db_session=db_session)
    if new_user:
        return new_user

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Internal server error")


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(
    request_data: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db_session: DbSession,
):
    user = await user_service.get_by_email(user_email=request_data.email,db_session=db_session)

    if user:
        await user_service.restore_password(user=user, db_session=db_session,background_tasks=background_tasks)

    return {
        "message": "Check your email for password reset instructions.",
    }


@router.post("/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(
    request_data: ResetPasswordRequest,
    db_session: DbSession,
):
    await user_service.reset_password(request_data=request_data, db_session=db_session)

    return {
        "message": "Password reset successfully. You can now log in with your new password.",
    }


@router.patch("/me/password", status_code=status.HTTP_200_OK)
async def change_password(
    password_data:
    ChangePasswordRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    if not auth_service.verify_password(password_data.current_password, current_user.password_hashed):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.password_hashed = await auth_service.hash_password(password_data.new_password)

    await db.execute(
        sql_delete(PasswordResetToken).where(
            PasswordResetToken.user_id == current_user.id,
        ),
    )

    await db.commit()
    return {"message": "Password changed successfully"}


@router.get(
    "/{user_id}",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
    description="Get user by id",
)
async def get_user(user_id: int, db_session: DbSession):
    user = await user_service.get_user(user_id=user_id, db_session=db_session)
    if user:
        return user

    raise UserNotFoundException


@router.get(
    "/{user_id}/articles",
    response_model=PaginatedArticleResponse,
    status_code=status.HTTP_200_OK,
)
async def get_user_articles(
    user_id: int,
    db_session: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = settings.articles_per_page,
):
    user = await user_service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    # #region agent log
    with open(r"c:\Users\Ukroppio\PycharmProjects\OnlineJournal\debug-1def58.log", "a", encoding="utf-8") as _f:
        _f.write(json.dumps({"sessionId": "1def58", "runId": "post-fix", "hypothesisId": "A", "location": "src/user/router.py:get_user_articles", "message": "user articles pagination args", "data": {"user_id": user_id, "skip": skip, "limit": limit}, "timestamp": int(time.time() * 1000)}) + "\n")
    # #endregion

    return await user_service.get_user_articles(
        skip=skip,
        limit=limit,
        user_id=user_id,
        db_session=db_session,
    )


@router.patch(
    "/{user_id}",
    response_model=UserUpdate,
    status_code=status.HTTP_200_OK,
)
async def update_user(
        user_id: int,
        user_data: UserUpdate,
        curr_user: CurrentUser,
        db_session: DbSession,
):

    if user_id != curr_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update the user",
        )

    user = await user_service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    updated_user = await user_service.update_user(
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
async def delete_user(
        user_id: int,
        curr_user:CurrentUser,
        db_session: DbSession
):
    if user_id != curr_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update the user",
        )
    user = await user_service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    old_file = user.image

    await db_session.delete(user)
    await db_session.commit()

    if old_file:
        await delete_profile_image(old_file)


@router.patch("/{user_id}/picture", response_model=UserPrivate)
async def upload_profile_picture(
    user_id: int,
    file: UploadFile,
    current_user: CurrentUser,
    db_session: DbSession,
):
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this user's picture",
        )

    updated_user = await user_service.upload_profile_picture(
        file=file,
        current_user=current_user,
        db_session=db_session,
    )
    return updated_user


@router.delete("/{user_id}/picture", response_model=UserPrivate)
async def delete_user_picture(
    user_id: int,
    current_user: CurrentUser,
    db_session: DbSession,
):
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this user's picture",
        )

    updated_user = await user_service.delete_user_picture(
        current_user=current_user,
        db_session=db_session
    )
    return updated_user