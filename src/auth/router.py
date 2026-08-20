import logging
from typing import List, Annotated
#from uuid import UUID

from fastapi import Depends, APIRouter, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from src.article.router import UserNotFoundException
from src.auth.schemas import Token
from src.database import DbSession
from src.article.schemas import ArticleResponse
from src.user.schemas import UserPublic, UserCreate, UserUpdate, UserPrivate
from src.database import get_db, Base, engine



router = APIRouter()

@router.post("/token", response_model=Token)
async def login_for_access_token(
        form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
        db_session: DbSession,
):


