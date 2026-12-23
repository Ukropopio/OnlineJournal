from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.schedule.schemas import ScheduledLessonResponse
from src.schedule.models import ScheduledLesson, ScheduledWeek
from src.schedule.schemas import (
    ScheduledLessonCreate,
    ScheduledLessonUpdate,
    ScheduledWeekCreate,
    ScheduledWeekResponse,
)
from src.user.models import User

SCHEDULE_MANAGER_ROLE = "admin"


def _check_schedule_permissions(curr_user: User) -> None:
    """Allow only users with the schedule-manager role to modify schedules."""
    role = getattr(curr_user.role, "value", curr_user.role)

    if role != SCHEDULE_MANAGER_ROLE:
        raise PermissionError("You don't have permission to manage schedules")


async def create_scheduled_week(
    week: ScheduledWeekCreate,
    curr_user: User,
    db_session: AsyncSession,
) -> ScheduledWeek:
    _check_schedule_permissions(curr_user)

    new_week = ScheduledWeek(**week.model_dump())
    db_session.add(new_week)
    await db_session.commit()
    await db_session.refresh(new_week)

    return new_week


async def get_scheduled_weeks(
    skip: int,
    limit: int,
    db_session: AsyncSession,
) -> list[ScheduledWeekResponse]:
    result = await db_session.execute(
        select(ScheduledWeek)
        .order_by(
            ScheduledWeek.year.desc(),
            ScheduledWeek.week_number.desc(),
        )
        .offset(skip)
        .limit(limit)
    )
    weeks = result.scalars().all()

    paginated_weeks = [ScheduledWeekResponse.model_validate(week) for week in weeks]
    return paginated_weeks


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

    paginated_lessons = [
        ScheduledLessonResponse.model_validate(lesson) for lesson in lessons
    ]
    return paginated_lessons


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

    update_data = new_lesson.model_dump(
        exclude_unset=True,
        exclude_none=True,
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
