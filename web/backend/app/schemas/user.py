from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str | None = None
    created_at: datetime


class UserUpdate(BaseModel):
    full_name: str | None = Field(None, max_length=255)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class DeleteAccountRequest(BaseModel):
    password: str
    confirm: str = Field(description="Must be the exact string DELETE")


class DeleteAccountResult(BaseModel):
    deleted: bool = True
    removed: dict[str, int]


class ExportedCheckIn(BaseModel):
    checkin_date: date
    mood_score: int
    energy_score: int
    note: str | None = None


class ExportedJournalEntry(BaseModel):
    title: str
    content: str
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class ExportedHabit(BaseModel):
    name: str
    color: str
    target_per_week: int
    is_archived: bool
    completed_dates: list[date]


class ExportedTag(BaseModel):
    name: str
    color: str


class AccountExport(BaseModel):
    exported_at: datetime
    email: str
    full_name: str | None = None
    member_since: datetime
    checkins: list[ExportedCheckIn]
    journal_entries: list[ExportedJournalEntry]
    habits: list[ExportedHabit]
    tags: list[ExportedTag]
    counts: dict[str, int]
