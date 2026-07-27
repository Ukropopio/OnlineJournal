from __future__ import annotations

from typing import TYPE_CHECKING
from datetime import datetime, timezone, UTC
from enum import unique
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text,Column
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase

from src.database import Base

if TYPE_CHECKING:
    from src.auth.models import UserEntity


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
    author: Mapped["UserEntity"] = relationship(back_populates="posts")