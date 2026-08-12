from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


# Define Base class for ORM models
class Base(DeclarativeBase):
    pass


DATABASE_URL = "sqlite+aiosqlite:///./blog.db"

# Create synchronous database engine
engine = create_async_engine(DATABASE_URL,
                       connect_args={"check_same_thread": False},
                       )

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    )


# Dependency to get a new database session
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db)]