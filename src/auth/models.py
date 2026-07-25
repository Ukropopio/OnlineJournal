from __future__ import annotations

from datetime import datetime, timezone, UTC
from enum import unique
from uuid import uuid4

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text,Column
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase


# Define Base class for ORM models
class Base(DeclarativeBase):
    pass


class UserEntity(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "Authorization"}

    #account_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4, unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )
    user_name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    password_hash: Mapped[str] = mapped_column(
        String(67),
        nullable=False,
    )
    image: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        default=None,
    )
    posts: Mapped[list[ArticleEntity]] = relationship(back_populates="author")


    @property
    def image_path(self) -> str:
        if self.image:
            return f"/media/profile_pics/{self.image}"
        return "/static/profile_pics/default.jpg"


class ArticleEntity(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    date_posted: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )
    likes: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
    )
    author: Mapped[UserEntity] = relationship(back_populates="posts")