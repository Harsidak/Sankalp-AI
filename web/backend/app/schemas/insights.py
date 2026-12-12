from uuid import UUID

from pydantic import BaseModel


class HabitMoodImpact(BaseModel):
    habit_id: UUID
    name: str
    color: str
    days_done: int
    days_missed: int
    mood_when_done: float | None = None
    mood_when_missed: float | None = None
    delta: float | None = None


class WeekdayMood(BaseModel):
    weekday: int
    label: str
    avg_mood: float | None = None
    avg_energy: float | None = None
    checkins: int


class MoodBucket(BaseModel):
    score: int
    count: int


class TagMood(BaseModel):
    name: str
    color: str
    entries: int
    avg_mood: float | None = None


class InsightsSummary(BaseModel):
    range_days: int
    habit_impact: list[HabitMoodImpact]
    weekday: list[WeekdayMood]
    mood_distribution: list[MoodBucket]
    tag_mood: list[TagMood]
    best_weekday: str | None = None
    hardest_weekday: str | None = None
    headline: str | None = None
