from typing import Annotated

from fastapi import Depends, APIRouter, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from src.auth import service as auth_service
from src.auth.schemas import Token
from src.auth.service import CurrentUser
from src.user import service as user_service
from src.user.schemas import UserPrivate
from src.database import DbSession


router = APIRouter()


@router.post("/token", response_model=Token)
async def login_for_access_token(
        form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
        db_session: DbSession,
):
    user = await user_service.get_by_email(
        user_email=form_data.username,
        db_session=db_session,
    )

    if not user or not auth_service.verify_password(
            plain_password=form_data.password,
            hashed_password=user.password_hashed,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = await auth_service.log_in(user_id=user.id)
    return token


@router.get("/me", response_model=UserPrivate)
async def get_current_user(current_user: CurrentUser):
    return current_user


