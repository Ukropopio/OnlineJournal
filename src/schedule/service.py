from datetime import date, time, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.schedule.models import ScheduledLesson, ScheduledWeek, Subject
from src.schedule.schemas import (
    ScheduledLessonCreate,
    ScheduledLessonResponse,
    ScheduledLessonUpdate,
    ScheduledWeekCreate,
    ScheduledWeekResponse,
    SubjectResponse,
)
from src.user.models import User

SCHEDULE_MANAGER_ROLE = "admin"


def _check_schedule_permissions(curr_user: User) -> None:
    """Allow only users with the admin role to modify schedules."""
    role = getattr(curr_user.role, "value", curr_user.role)
    if role != SCHEDULE_MANAGER_ROLE:
        raise PermissionError("You don't have permission to manage schedules")


def _week_start(value: date | None = None) -> date:
    """Normalize a date to Monday of its ISO week."""
    selected_date = value or date.today()
    return selected_date - timedelta(days=selected_date.weekday())


async def _ensure_week_exists(
    scheduled_week_id: int,
    db_session: AsyncSession,
) -> None:
    week_id = await db_session.scalar(
        select(ScheduledWeek.id).where(ScheduledWeek.id == scheduled_week_id)
    )
    if week_id is None:
        raise ValueError("Scheduled week not found")


async def _ensure_subject_exists(
    subject_id: int,
    db_session: AsyncSession,
) -> None:
    found_subject_id = await db_session.scalar(
        select(Subject.id).where(Subject.id == subject_id)
    )
    if found_subject_id is None:
        raise ValueError("Subject not found")


async def _ensure_no_lesson_overlap(
    *,
    scheduled_week_id: int,
    day_of_week: int,
    start_time: time,
    end_time: time,
    db_session: AsyncSession,
    exclude_lesson_id: int | None = None,
) -> None:
    statement = select(ScheduledLesson.id).where(
        ScheduledLesson.scheduled_week_id == scheduled_week_id,
        ScheduledLesson.day_of_week == day_of_week,
        ScheduledLesson.start_time < end_time,
        ScheduledLesson.end_time > start_time,
    )

    if exclude_lesson_id is not None:
        statement = statement.where(ScheduledLesson.id != exclude_lesson_id)

    overlapping_lesson_id = await db_session.scalar(statement)
    if overlapping_lesson_id is not None:
        raise ValueError("Lesson time overlaps with another lesson")


async def create_scheduled_week(
    week: ScheduledWeekCreate,
    curr_user: User,
    db_session: AsyncSession,
) -> ScheduledWeek:
    _check_schedule_permissions(curr_user)

    week_date = _week_start(week.week_date)
    new_week = ScheduledWeek(
        week_date=week_date,
        year=week_date.isocalendar().year,
    )
    db_session.add(new_week)

    try:
        await db_session.commit()
    except IntegrityError as exc:
        await db_session.rollback()
        raise ValueError("A schedule for this week already exists") from exc

    await db_session.refresh(new_week)
    return new_week


async def get_scheduled_weeks(
    skip: int,
    limit: int,
    db_session: AsyncSession,
    week_date: date | None = None,
) -> list[ScheduledWeekResponse]:
    statement = select(ScheduledWeek).order_by(ScheduledWeek.week_date.desc())

    if week_date is not None:
        statement = statement.where(ScheduledWeek.week_date == _week_start(week_date))

    result = await db_session.execute(statement.offset(skip).limit(limit))
    weeks = result.scalars().all()

    return [ScheduledWeekResponse.model_validate(week) for week in weeks]


async def get_scheduled_week(
    week_id: int,
    db_session: AsyncSession,
) -> ScheduledWeek | None:
    result = await db_session.execute(
        select(ScheduledWeek).where(ScheduledWeek.id == week_id)
    )
    return result.scalar_one_or_none()


async def create_lesson(
    lesson: ScheduledLessonCreate,
    curr_user: User,
    db_session: AsyncSession,
) -> ScheduledLesson:
    _check_schedule_permissions(curr_user)

    await _ensure_week_exists(lesson.scheduled_week_id, db_session)
    await _ensure_subject_exists(lesson.subject_id, db_session)
    await _ensure_no_lesson_overlap(
        scheduled_week_id=lesson.scheduled_week_id,
        day_of_week=lesson.day_of_week,
        start_time=lesson.start_time,
        end_time=lesson.end_time,
        db_session=db_session,
    )

    new_lesson = ScheduledLesson(**lesson.model_dump())
    db_session.add(new_lesson)
    await db_session.commit()
    await db_session.refresh(new_lesson)

    return new_lesson


async def get_scheduled_lessons(
    db_session: AsyncSession,
    scheduled_week_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[ScheduledLessonResponse]:
    statement = select(ScheduledLesson).order_by(
        ScheduledLesson.day_of_week,
        ScheduledLesson.start_time,
    )

    if scheduled_week_id is not None:
        statement = statement.where(
            ScheduledLesson.scheduled_week_id == scheduled_week_id
        )

    result = await db_session.execute(statement.offset(skip).limit(limit))
    lessons = result.scalars().all()

    return [ScheduledLessonResponse.model_validate(lesson) for lesson in lessons]


async def get_scheduled_lesson(
    lesson_id: int,
    db_session: AsyncSession,
) -> ScheduledLesson | None:
    result = await db_session.execute(
        select(ScheduledLesson).where(ScheduledLesson.id == lesson_id)
    )

    return result.scalar_one_or_none()


async def partial_update_lesson(
    og_lesson: ScheduledLesson,
    new_lesson: ScheduledLessonUpdate,
    curr_user: User,
    db_session: AsyncSession,
) -> ScheduledLesson:
    _check_schedule_permissions(curr_user)

    update_data = new_lesson.model_dump(exclude_unset=True, exclude_none=True)
    if not update_data:
        return og_lesson

    scheduled_week_id = update_data.get(
        "scheduled_week_id", og_lesson.scheduled_week_id
    )
    subject_id = update_data.get("subject_id", og_lesson.subject_id)
    day_of_week = update_data.get("day_of_week", og_lesson.day_of_week)
    start_time = update_data.get("start_time", og_lesson.start_time)
    end_time = update_data.get("end_time", og_lesson.end_time)

    if end_time <= start_time:
        raise ValueError("end_time must be later than start_time")

    await _ensure_week_exists(scheduled_week_id, db_session)
    await _ensure_subject_exists(subject_id, db_session)
    await _ensure_no_lesson_overlap(
        scheduled_week_id=scheduled_week_id,
        day_of_week=day_of_week,
        start_time=start_time,
        end_time=end_time,
        db_session=db_session,
        exclude_lesson_id=og_lesson.id,
    )

    for field, value in update_data.items():
        setattr(og_lesson, field, value)

    await db_session.commit()
    await db_session.refresh(og_lesson)

    return og_lesson


async def delete_lesson(
    lesson_id: int,
    curr_user: User,
    db_session: AsyncSession,
) -> bool:
    _check_schedule_permissions(curr_user)

    lesson = await get_scheduled_lesson(lesson_id, db_session)
    if lesson is None:
        return False

    await db_session.delete(lesson)
    await db_session.commit()

    return True


async def delete_scheduled_week(
    week_id: int,
    curr_user: User,
    db_session: AsyncSession,
) -> bool:
    _check_schedule_permissions(curr_user)

    week = await get_scheduled_week(week_id, db_session)
    if week is None:
        return False

    await db_session.delete(week)
    await db_session.commit()

    return True


async def get_subjects(db_session: AsyncSession) -> list[SubjectResponse]:
    result = await db_session.execute(select(Subject).order_by(Subject.name))

    return [SubjectResponse.model_validate(item) for item in result.scalars().all()]
