from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

HEX_COLOR = r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$"


def _not_in_future(value: date) -> date:
    if value > date.today():
        raise ValueError("date cannot be in the future")
    return value


PastDate = Annotated[date, AfterValidator(_not_in_future)]
TagName = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=50)
]


class CheckInCreate(BaseModel):
    mood_score: int = Field(ge=1, le=5)
    energy_score: int = Field(ge=1, le=5)
    note: str | None = Field(None, max_length=2000)
    checkin_date: PastDate | None = None


class CheckInUpdate(BaseModel):
    mood_score: int | None = Field(None, ge=1, le=5)
    energy_score: int | None = Field(None, ge=1, le=5)
    note: str | None = Field(None, max_length=2000)


class CheckInRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    mood_score: int
    energy_score: int
    note: str | None = None
    checkin_date: date
    created_at: datetime


class StreakRead(BaseModel):
    current_streak: int
    longest_streak: int
    checked_in_today: bool


class TagCreate(BaseModel):
    name: TagName
    color: str = Field("#6366f1", pattern=HEX_COLOR)


class TagUpdate(BaseModel):
    name: TagName | None = None
    color: str | None = Field(None, pattern=HEX_COLOR)


class TagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    color: str


class TagWithCount(TagRead):
    entry_count: int = 0


class JournalCreate(BaseModel):
    title: str = Field("Untitled", max_length=255)
    content: str = Field(min_length=1)
    tag_ids: list[UUID] = Field(default_factory=list)


class JournalUpdate(BaseModel):
    title: str | None = Field(None, max_length=255)
    content: str | None = Field(None, min_length=1)
    tag_ids: list[UUID] | None = None


class JournalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    content: str
    tags: list[TagRead]
    created_at: datetime
    updated_at: datetime


class HabitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    icon: str | None = Field(None, max_length=50)
    color: str = Field("#10b981", pattern=HEX_COLOR)
    target_per_week: int = Field(7, ge=1, le=7)


class HabitUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    icon: str | None = Field(None, max_length=50)
    color: str | None = Field(None, pattern=HEX_COLOR)
    target_per_week: int | None = Field(None, ge=1, le=7)
    is_archived: bool | None = None


class HabitRead(BaseModel):
    id: UUID
    name: str
    icon: str | None = None
    color: str
    target_per_week: int
    is_archived: bool
    created_at: datetime
    completed_dates: list[date]
    current_streak: int
    longest_streak: int
    completed_today: bool


class HabitLogToggle(BaseModel):
    completed_date: PastDate | None = None


class HabitLogResult(BaseModel):
    habit_id: UUID
    completed_date: date
    completed: bool
    current_streak: int
    longest_streak: int


class MoodPoint(BaseModel):
    day: date
    mood: float | None = None
    energy: float | None = None


class TagFrequency(BaseModel):
    name: str
    color: str
    count: int


class HabitCompletion(BaseModel):
    habit_id: UUID
    name: str
    color: str
    completions: int
    target: int
    current_streak: int


class DashboardSummary(BaseModel):
    range_days: int
    mood_trend: list[MoodPoint]
    average_mood: float | None = None
    average_energy: float | None = None
    checkin_count: int
    journal_count: int
    top_tags: list[TagFrequency]
    habit_completions: list[HabitCompletion]
    longest_active_streak: int
