import logging

from fastapi import Depends, APIRouter, HTTPException, status, UploadFile

from src.auth.service import CurrentUser
from src.database import DbSession
from src.article.router import UserNotFoundException
from src.article.schemas import ArticleResponse
from src.user.schemas import UserPublic, UserCreate, UserUpdate, UserPrivate
from src.user import service

from PIL import UnidentifiedImageError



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
    "/{user_id}/articles",
    response_model=list[ArticleResponse],
    status_code=status.HTTP_200_OK,
)
async def get_user_articles(user_id: int, db_session: DbSession):
    user = await service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    articles = await service.get_user_articles(user_id=user_id, db_session=db_session)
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
async def delete_user(user_id: int, curr_user:CurrentUser, db_session: DbSession):
    if user_id != curr_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update the user",
        )
    user = await service.get_user(user_id=user_id, db_session=db_session)
    if not user:
        raise UserNotFoundException

    await db_session.delete(user)
    await db_session.commit()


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

    updated_user = await upload_profile_picture(user_id=user_id, file=file, current_user=current_user, db_session=db_session)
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

    old_filename = current_user.image_file

    if old_filename is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile picture to delete",
        )

    current_user.image_file = None
    await db_session.commit()
    await db_session.refresh(current_user)

    await delete_profile_image(old_filename)

    return current_user