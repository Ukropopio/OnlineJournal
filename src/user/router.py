import logging

from fastapi import (
    Depends,
    APIRouter,
    HTTPException,
    status,
    UploadFile,
    BackgroundTasks
)
from sqlalchemy import delete as sql_delete

from src.auth.service import CurrentUser, verify_password, hash_password
from src.auth import service as auth_service
from src.config import settings
from src.database import DbSession
from src.article.router import UserNotFoundException
from src.article.schemas import ArticleResponse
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
from src.user import service as user_service
from src.user.utils import (
    send_email,
    send_password_reset_email,
    delete_profile_image,
    upload_profile_image
)


from botocore.exceptions import ClientError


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
    response_model=list[ArticleResponse],
    status_code=status.HTTP_200_OK,
)
async def get_user_articles(user_id: int, db_session: DbSession):
    user = await user_service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    articles = await user_service.get_user_articles(
        skip=0,
        limit=settings.articles_per_page,
        user_id=user_id,
        db_session=db_session,
    )
    if not articles:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User has no articles",
        )

    return articles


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

    updated_user = await delete_user_picture(
        user_id=user_id,
        current_user=current_user,
        db_session=db_session
    )
    return updated_user