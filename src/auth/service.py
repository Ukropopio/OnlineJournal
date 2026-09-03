import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy import inspect as sa_inspect, select
from typing_extensions import Annotated

from src.auth.schemas import Token
from src.config import settings
from src.database import DbSession
from src.user.models import User

InvalidTokenException = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(password_hash.hash, password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def generate_reset_token() -> str:
    return secrets.token_urlsafe(32)


def hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.access_token_expire_minutes,
        )
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key.get_secret_value(),
        algorithm=settings.algorithm,
    )
    return encoded_jwt


def verify_access_token(token: str) -> str | None:
    """Verify a JWT access token and return the subject (user id) if valid."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    else:
        return payload.get("sub")


async def log_in(user_id:int) -> Token:
    # Create access token with user id as subject
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": str(user_id)},
        expires_delta=access_token_expires,
    )
    return Token(access_token=access_token, token_type="bearer")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db_session: DbSession
):
    user_id = verify_access_token(token)
    if user_id is None:
        raise InvalidTokenException

    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError):
        raise InvalidTokenException

    result = await db_session.execute(
        select(User).where(User.id == user_id_int)
    )
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # #region agent log
    import json, time
    with open(r"c:\Users\Ukroppio\PycharmProjects\OnlineJournal\debug-1def58.log", "a", encoding="utf-8") as _f:
        _f.write(json.dumps({"sessionId": "1def58", "runId": "post-fix", "hypothesisId": "D", "location": "src/auth/service.py:get_current_user", "message": "auth user relationship load", "data": {"user_id": user.id, "articles_unloaded": "articles" in sa_inspect(user).unloaded}, "timestamp": int(time.time() * 1000)}) + "\n")
    # #endregion
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]