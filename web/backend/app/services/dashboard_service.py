from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.wellness import CheckIn, EntryTag, Habit, HabitLog, JournalEntry, Tag
from app.schemas.wellness import DashboardSummary, HabitCompletion, MoodPoint, TagFrequency
from app.services import habit_service
from app.services.streaks import current_streak


def _round(value) -> float | None:
    return None if value is None else round(float(value), 2)


async def mood_trend(db: AsyncSession, user_id: UUID, start: date, end: date) -> list[MoodPoint]:
    """One point per day; days without a check-in are null so the chart line breaks."""
    rows = await db.execute(
        select(CheckIn.checkin_date, CheckIn.mood_score, CheckIn.energy_score).where(
            CheckIn.user_id == user_id, CheckIn.checkin_date.between(start, end)
        )
    )
    by_day = {row.checkin_date: row for row in rows}
    points = []
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        row = by_day.get(day)
        points.append(
            MoodPoint(
                day=day,
                mood=row.mood_score if row else None,
                energy=row.energy_score if row else None,
            )
        )
    return points


async def mood_averages(db: AsyncSession, user_id: UUID, start: date, end: date):
    avg_mood, avg_energy, count = (
        await db.execute(
            select(
                func.avg(CheckIn.mood_score),
                func.avg(CheckIn.energy_score),
                func.count(CheckIn.id),
            ).where(CheckIn.user_id == user_id, CheckIn.checkin_date.between(start, end))
        )
    ).one()
    return _round(avg_mood), _round(avg_energy), count


async def top_tags(db: AsyncSession, user_id: UUID, start: date, end: date, limit: int = 8):
    uses = func.count(EntryTag.entry_id)
    rows = await db.execute(
        select(Tag.name, Tag.color, uses.label("uses"))
        .join(EntryTag, EntryTag.tag_id == Tag.id)
        .join(JournalEntry, JournalEntry.id == EntryTag.entry_id)
        .where(Tag.user_id == user_id, func.date(JournalEntry.created_at).between(start, end))
        .group_by(Tag.id, Tag.name, Tag.color)
        .order_by(uses.desc(), Tag.name)
        .limit(limit)
    )
    return [TagFrequency(name=r.name, color=r.color, count=r.uses) for r in rows]


async def journal_count(db: AsyncSession, user_id: UUID, start: date, end: date) -> int:
    return await db.scalar(
        select(func.count(JournalEntry.id)).where(
            JournalEntry.user_id == user_id,
            func.date(JournalEntry.created_at).between(start, end),
        )
    )


async def habit_completions(db: AsyncSession, user_id: UUID, start: date, end: date):
    # LEFT JOIN keeps habits with zero completions in the window.
    completions = func.count(HabitLog.id)
    rows = await db.execute(
        select(Habit.id, Habit.name, Habit.color, Habit.target_per_week, completions.label("completions"))
        .outerjoin(
            HabitLog,
            (HabitLog.habit_id == Habit.id) & HabitLog.completed_date.between(start, end),
        )
        .where(Habit.user_id == user_id, Habit.is_archived.is_(False))
        .group_by(Habit.id, Habit.name, Habit.color, Habit.target_per_week)
        .order_by(completions.desc(), Habit.name)
    )
    # Streaks span the whole history, not just the window.
    habits = {h.id: h for h in await habit_service.list_habits(db, user_id)}
    return [
        HabitCompletion(
            habit_id=r.id,
            name=r.name,
            color=r.color,
            completions=r.completions,
            target=r.target_per_week,
            current_streak=current_streak(log.completed_date for log in habits[r.id].logs),
        )
        for r in rows
    ]


async def build_summary(db: AsyncSession, user_id: UUID, days: int = 30) -> DashboardSummary:
    end = date.today()
    start = end - timedelta(days=days - 1)
    avg_mood, avg_energy, checkin_count = await mood_averages(db, user_id, start, end)
    habits = await habit_completions(db, user_id, start, end)
    return DashboardSummary(
        range_days=days,
        mood_trend=await mood_trend(db, user_id, start, end),
        average_mood=avg_mood,
        average_energy=avg_energy,
        checkin_count=checkin_count,
        journal_count=await journal_count(db, user_id, start, end),
        top_tags=await top_tags(db, user_id, start, end),
        habit_completions=habits,
        longest_active_streak=max((h.current_streak for h in habits), default=0),
    )
