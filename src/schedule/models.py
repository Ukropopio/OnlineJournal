from datetime import time, date

from sqlalchemy import CheckConstraint, ForeignKey, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class ScheduledWeek(Base):
    __tablename__ = "scheduled_weeks"

    id: Mapped[int] = mapped_column(primary_key=True)

    week_date: Mapped[date] = mapped_column(
        default=lambda: date.today().fromordinal(
            date.today().toordinal() - date.today().weekday()
        ),
        unique=True,
        index=True,
    )

    year: Mapped[int] = mapped_column(
        default=lambda: date.today().year,
    )

    lessons: Mapped[list["ScheduledLesson"]] = relationship(
        back_populates="scheduled_week",
        cascade="all, delete-orphan",
    )


class Subject(Base):
    __tablename__ = "subject"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )


class ScheduledLesson(Base):
    __tablename__ = "scheduled_lessons"

    id: Mapped[int] = mapped_column(primary_key=True)

    scheduled_week_id: Mapped[int] = mapped_column(
        ForeignKey("scheduled_weeks.id", ondelete="CASCADE"),
        index=True,
    )

    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subject.id"),
        index=True,
    )

    day_of_week: Mapped[int] = mapped_column()

    start_time: Mapped[time] = mapped_column(Time)

    end_time: Mapped[time] = mapped_column(Time)

    scheduled_week: Mapped["ScheduledWeek"] = relationship(
        back_populates="lessons",
    )

    __table_args__ = (
        CheckConstraint("day_of_week >= 1 AND day_of_week <= 7", name="ck_day_range"),
    )
