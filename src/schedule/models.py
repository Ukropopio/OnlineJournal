from datetime import date, time, timedelta

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


def _current_week_start() -> date:
    """Return Monday of the current ISO week."""
    today = date.today()
    return today - timedelta(days=today.weekday())


class ScheduledWeek(Base):
    __tablename__ = "scheduled_weeks"

    id: Mapped[int] = mapped_column(primary_key=True)
    week_date: Mapped[date] = mapped_column(
        Date,
        default=_current_week_start,
        unique=True,
        index=True,
        nullable=False,
    )
    year: Mapped[int] = mapped_column(
        Integer,
        default=lambda: _current_week_start().isocalendar().year,
        nullable=False,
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
        nullable=False,
    )

    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subject.id"),
        index=True,
        nullable=False,
    )
    day_of_week: Mapped[int] = mapped_column(nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    scheduled_week: Mapped["ScheduledWeek"] = relationship(
        back_populates="lessons",
    )

    __table_args__ = (
        CheckConstraint(
            "day_of_week >= 1 AND day_of_week <= 7",
            name="ck_day_range",
        ),
        CheckConstraint(
            "start_time < end_time",
            name="ck_lesson_time_range",
        ),
    )
