from typing import Annotated
from datetime import time

from pydantic import BaseModel, ConfigDict, Field


class ScheduledWeekCreate(BaseModel):
    week_number: int
    year: int


class ScheduledWeekResponse(BaseModel):
    id: int
    week_number: int
    year: int

    model_config = ConfigDict(from_attributes=True)


class ScheduledLessonCreate(BaseModel):
    subject_id: int
    scheduled_week_id: int
    day_of_week: int = Field(ge=1, le=7)
    start_time: time
    end_time: time


class ScheduledLessonUpdate(BaseModel):
    subject_id: int | None = None
    scheduled_week_id: int | None = None
    day_of_week: int | None = Field(default=None, ge=1, le=7)
    start_time: time | None = None
    end_time: time | None = None


class ScheduledLessonResponse(BaseModel):
    id: int
    subject_id: int
    scheduled_week_id: int
    day_of_week: int
    start_time: time
    end_time: time

    model_config = ConfigDict(from_attributes=True)