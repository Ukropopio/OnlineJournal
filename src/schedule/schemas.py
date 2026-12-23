from datetime import date, time

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ScheduledWeekCreate(BaseModel):
    week_date: date | None = None


class ScheduledWeekResponse(BaseModel):
    id: int
    week_date: date
    year: int

    model_config = ConfigDict(from_attributes=True)


class SubjectResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class ScheduledLessonCreate(BaseModel):
    subject_id: int = Field(gt=0)
    scheduled_week_id: int = Field(gt=0)
    day_of_week: int = Field(ge=1, le=7)
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be later than start_time")
        return self


class ScheduledLessonUpdate(BaseModel):
    subject_id: int | None = Field(default=None, gt=0)
    scheduled_week_id: int | None = Field(default=None, gt=0)
    day_of_week: int | None = Field(default=None, ge=1, le=7)
    start_time: time | None = None
    end_time: time | None = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError("end_time must be later than start_time")
        return self


class ScheduledLessonResponse(BaseModel):
    id: int
    subject_id: int
    scheduled_week_id: int
    day_of_week: int
    start_time: time
    end_time: time

    model_config = ConfigDict(from_attributes=True)
