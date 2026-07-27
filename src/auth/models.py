from datetime import datetime, timezone, UTC
from enum import unique
from uuid import uuid4

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text,Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing_extensions import TYPE_CHECKING

from src.database import Base

if TYPE_CHECKING:
    from src.article.models import UserEntity


class UserEntity(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "Authorization"}

    #account_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4, unique=True, nullable=False)
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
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
    password_hash: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    image: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        default=None,
    )
    posts: Mapped[list["ArticleEntity"]] = relationship(back_populates="author")


    @property
    def image_path(self) -> str:
        if self.image:
            return f"/media/profile_pics/{self.image}"
        return "/static/profile_pics/default.jpg"


