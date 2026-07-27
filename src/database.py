from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session


# Define Base class for ORM models
class Base(DeclarativeBase):
    pass

DATABASE_URL = "sqlite:///./journal.db"

# Create synchronous database engine
engine = create_engine(DATABASE_URL,
                       echo=True,
                       connect_args= False,
                       )

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Dependency to get a new database session
def get_db():
    with SessionLocal() as db:
        yield db

DbSession = Annotated[Session, Depends(get_db)]