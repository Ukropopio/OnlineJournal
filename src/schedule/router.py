from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.service import get_current_user
from src.database import get_db
from src.schedule import service as schedule_service
from src.schedule.models import ScheduledLesson, ScheduledWeek
from src.schedule.schemas import (
    ScheduledLessonCreate,
    ScheduledLessonResponse,
    ScheduledLessonUpdate,
    ScheduledWeekCreate,
    ScheduledWeekResponse,
    SubjectResponse,
)
from src.user.models import User

router = APIRouter()

DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def _value_error_to_http(exc: ValueError) -> HTTPException:
    detail = str(exc)
    lowered_detail = detail.lower()

    if "not found" in lowered_detail:
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
        )

    if "overlap" in lowered_detail or "already exists" in lowered_detail:
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail,
        )

    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=detail,
    )


def _permission_error_to_http(exc: PermissionError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=str(exc),
    )


@router.post(
    "/weeks",
    response_model=ScheduledWeekResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_scheduled_week(
    week: ScheduledWeekCreate,
    curr_user: CurrentUser,
    db_session: DbSession,
) -> ScheduledWeek:
    try:
        return await schedule_service.create_scheduled_week(
            week=week,
            curr_user=curr_user,
            db_session=db_session,
        )
    except PermissionError as exc:
        raise _permission_error_to_http(exc) from exc
    except ValueError as exc:
        raise _value_error_to_http(exc) from exc


@router.get("/weeks", response_model=list[ScheduledWeekResponse])
async def get_scheduled_weeks(
    curr_user: CurrentUser,
    db_session: DbSession,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    week_date: Annotated[date | None, Query()] = None,
) -> list[ScheduledWeekResponse]:
    return await schedule_service.get_scheduled_weeks(
        skip=skip,
        limit=limit,
        db_session=db_session,
        week_date=week_date,
    )


@router.get("/subjects", response_model=list[SubjectResponse])
async def get_subjects(
    curr_user: CurrentUser,
    db_session: DbSession,
) -> list[SubjectResponse]:
    return await schedule_service.get_subjects(db_session=db_session)


@router.get("/weeks/{week_id}", response_model=ScheduledWeekResponse)
async def get_scheduled_week(
    week_id: int,
    curr_user: CurrentUser,
    db_session: DbSession,
) -> ScheduledWeek:
    week = await schedule_service.get_scheduled_week(
        week_id=week_id,
        db_session=db_session,
    )

    if week is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled week not found",
        )

    return week


@router.delete(
    "/weeks/{week_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def delete_scheduled_week(
    week_id: int,
    curr_user: CurrentUser,
    db_session: DbSession,
) -> Response:
    try:
        deleted = await schedule_service.delete_scheduled_week(
            week_id=week_id,
            curr_user=curr_user,
            db_session=db_session,
        )
    except PermissionError as exc:
        raise _permission_error_to_http(exc) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled week not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/lessons",
    response_model=ScheduledLessonResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_lesson(
    lesson: ScheduledLessonCreate,
    curr_user: CurrentUser,
    db_session: DbSession,
) -> ScheduledLesson:
    try:
        return await schedule_service.create_lesson(
            lesson=lesson,
            curr_user=curr_user,
            db_session=db_session,
        )
    except PermissionError as exc:
        raise _permission_error_to_http(exc) from exc
    except ValueError as exc:
        raise _value_error_to_http(exc) from exc


@router.get("/lessons", response_model=list[ScheduledLessonResponse])
async def get_scheduled_lessons(
    curr_user: CurrentUser,
    db_session: DbSession,
    scheduled_week_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
) -> list[ScheduledLessonResponse]:
    return await schedule_service.get_scheduled_lessons(
        db_session=db_session,
        scheduled_week_id=scheduled_week_id,
        skip=skip,
        limit=limit,
    )


@router.get("/lessons/{lesson_id}", response_model=ScheduledLessonResponse)
async def get_scheduled_lesson(
    lesson_id: int,
    curr_user: CurrentUser,
    db_session: DbSession,
) -> ScheduledLesson:
    lesson = await schedule_service.get_scheduled_lesson(
        lesson_id=lesson_id,
        db_session=db_session,
    )

    if lesson is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled lesson not found",
        )

    return lesson


@router.patch("/lessons/{lesson_id}", response_model=ScheduledLessonResponse)
async def partial_update_lesson(
    lesson_id: int,
    lesson_data: ScheduledLessonUpdate,
    curr_user: CurrentUser,
    db_session: DbSession,
) -> ScheduledLesson:
    lesson = await schedule_service.get_scheduled_lesson(
        lesson_id=lesson_id,
        db_session=db_session,
    )

    if lesson is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled lesson not found",
        )

    try:
        return await schedule_service.partial_update_lesson(
            og_lesson=lesson,
            new_lesson=lesson_data,
            curr_user=curr_user,
            db_session=db_session,
        )
    except PermissionError as exc:
        raise _permission_error_to_http(exc) from exc
    except ValueError as exc:
        raise _value_error_to_http(exc) from exc


@router.delete(
    "/lessons/{lesson_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def delete_lesson(
    lesson_id: int,
    curr_user: CurrentUser,
    db_session: DbSession,
) -> Response:
    try:
        deleted = await schedule_service.delete_lesson(
            lesson_id=lesson_id,
            curr_user=curr_user,
            db_session=db_session,
        )
    except PermissionError as exc:
        raise _permission_error_to_http(exc) from exc

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheduled lesson not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
