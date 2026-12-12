from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ValidationError
from app.core.security import verify_password
from app.models.user import RefreshToken, User
from app.models.wellness import CheckIn, EntryTag, Habit, HabitLog, JournalEntry, Tag
from app.schemas.user import (
    AccountExport,
    DeleteAccountRequest,
    ExportedCheckIn,
    ExportedHabit,
    ExportedJournalEntry,
    ExportedTag,
)


async def count_owned_rows(db: AsyncSession, user_id: UUID) -> dict[str, int]:
    # The two child tables have no user_id of their own, so they are counted through their parent.
    queries = {
        "checkins": select(func.count()).where(CheckIn.user_id == user_id),
        "journal_entries": select(func.count()).where(JournalEntry.user_id == user_id),
        "tags": select(func.count()).where(Tag.user_id == user_id),
        "habits": select(func.count()).where(Habit.user_id == user_id),
        "habit_logs": select(func.count()).select_from(HabitLog).join(Habit).where(Habit.user_id == user_id),
        "entry_tags": select(func.count())
        .select_from(EntryTag)
        .join(JournalEntry)
        .where(JournalEntry.user_id == user_id),
        "refresh_tokens": select(func.count()).where(RefreshToken.user_id == user_id),
    }
    return {table: await db.scalar(query) for table, query in queries.items()}


async def export_account(db: AsyncSession, user: User) -> AccountExport:
    checkins = await db.scalars(
        select(CheckIn).where(CheckIn.user_id == user.id).order_by(CheckIn.checkin_date)
    )
    entries = await db.scalars(
        select(JournalEntry).where(JournalEntry.user_id == user.id).order_by(JournalEntry.created_at)
    )
    habits = await db.scalars(select(Habit).where(Habit.user_id == user.id).order_by(Habit.created_at))
    tags = await db.scalars(select(Tag).where(Tag.user_id == user.id).order_by(Tag.name))

    return AccountExport(
        exported_at=datetime.now(timezone.utc),
        email=user.email,
        full_name=user.full_name,
        member_since=user.created_at,
        checkins=[
            ExportedCheckIn(
                checkin_date=c.checkin_date,
                mood_score=c.mood_score,
                energy_score=c.energy_score,
                note=c.note,
            )
            for c in checkins
        ],
        journal_entries=[
            ExportedJournalEntry(
                title=e.title,
                content=e.content,
                tags=sorted(t.name for t in e.tags),
                created_at=e.created_at,
                updated_at=e.updated_at,
            )
            for e in entries
        ],
        habits=[
            ExportedHabit(
                name=h.name,
                color=h.color,
                target_per_week=h.target_per_week,
                is_archived=h.is_archived,
                completed_dates=sorted(log.completed_date for log in h.logs),
            )
            for h in habits
        ],
        tags=[ExportedTag(name=t.name, color=t.color) for t in tags],
        counts=await count_owned_rows(db, user.id),
    )


async def delete_account(db: AsyncSession, user: User, data: DeleteAccountRequest) -> dict[str, int]:
    """Deletes the users row; ON DELETE CASCADE removes everything the account owns."""
    if data.confirm != "DELETE":
        raise ValidationError("Type DELETE to confirm account deletion")
    if not verify_password(data.password, user.hashed_password):
        raise AuthenticationError("Password is incorrect")

    removed = await count_owned_rows(db, user.id)
    await db.delete(user)
    await db.flush()
    return removed
