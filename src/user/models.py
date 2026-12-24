from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.config import settings
from src.database import Base

if TYPE_CHECKING:
    from src.article.models import Article, Comment


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )
    password_hashed: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    image: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        default=None,
    )
    articles: Mapped[list[Article]] = relationship(
        back_populates="author",
        cascade="all, delete-orphan",
    )
    user_comments: Mapped[list[Comment]] = relationship(
        back_populates="author",
        passive_deletes=True,
    )
    reset_tokens: Mapped[list[PasswordResetToken]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    role: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        default="student",
    )

    @property
    def image_path(self) -> str:
        if self.image:
            key = f"profile_pics/{self.image}"
            if settings.s3_endpoint_url:
                endpoint = settings.s3_endpoint_url.rstrip("/")
                path = f"{endpoint}/{settings.s3_bucket_name}/{key}"
            else:
                path = f"https://{settings.s3_bucket_name}.s3.{settings.s3_region}.amazonaws.com/{key}"
            return path
        return "/static/profile_pics/default.jpg"


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )

    user: Mapped[User] = relationship(back_populates="reset_tokens")
