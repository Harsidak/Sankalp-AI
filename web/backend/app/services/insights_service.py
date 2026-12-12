from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import Integer, case, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models.wellness import CheckIn, EntryTag, Habit, HabitLog, JournalEntry, Tag
from app.schemas.insights import HabitMoodImpact, InsightsSummary, MoodBucket, TagMood, WeekdayMood

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Below this many days on either side a habit's mood difference is noise, not a signal.
MIN_DAYS_FOR_SIGNAL = 4


def _round(value) -> float | None:
    return None if value is None else round(float(value), 2)


def _weekday(db: AsyncSession):
    """0 = Monday .. 6 = Sunday, computed in SQL.

    MySQL's DAYOFWEEK is 1 = Sunday; SQLite (used by the tests) has strftime('%w'), 0 = Sunday.
    """
    if db.bind.dialect.name == "mysql":
        return (func.dayofweek(CheckIn.checkin_date) + 5) % 7
    return (cast(func.strftime("%w", CheckIn.checkin_date), Integer) + 6) % 7


async def habit_mood_impact(db: AsyncSession, user_id: UUID, start: date, end: date) -> list[HabitMoodImpact]:
    """Average mood on days each habit was kept versus days it was missed.

    Every habit is joined to every check-in day; the LEFT JOIN to habit_logs is
    NULL exactly on the days the habit was missed. A habit counts from the earlier
    of its creation and its first log, so back-filled history is not discarded.
    """
    done = HabitLog.id.isnot(None)
    missed = HabitLog.id.is_(None)

    # Needs its own alias: habit_logs is already in the outer FROM through the join.
    first_log = aliased(HabitLog)
    first_log_day = (
        select(func.min(first_log.completed_date))
        .where(first_log.habit_id == Habit.id)
        .correlate(Habit)
        .scalar_subquery()
    )
    created_day = func.date(Habit.created_at)
    tracked_from = case((first_log_day < created_day, first_log_day), else_=created_day)

    rows = await db.execute(
        select(
            Habit.id,
            Habit.name,
            Habit.color,
            func.count(case((done, 1))).label("days_done"),
            func.count(case((missed, 1))).label("days_missed"),
            func.avg(case((done, CheckIn.mood_score))).label("mood_done"),
            func.avg(case((missed, CheckIn.mood_score))).label("mood_missed"),
        )
        .select_from(Habit)
        .join(CheckIn, CheckIn.user_id == Habit.user_id)
        .outerjoin(
            HabitLog,
            (HabitLog.habit_id == Habit.id) & (HabitLog.completed_date == CheckIn.checkin_date),
        )
        .where(
            Habit.user_id == user_id,
            Habit.is_archived.is_(False),
            CheckIn.checkin_date.between(start, end),
            CheckIn.checkin_date >= tracked_from,
        )
        .group_by(Habit.id, Habit.name, Habit.color)
        .order_by(Habit.name)
    )

    impacts = []
    for row in rows:
        mood_done, mood_missed = _round(row.mood_done), _round(row.mood_missed)
        both_sides = mood_done is not None and mood_missed is not None
        impacts.append(
            HabitMoodImpact(
                habit_id=row.id,
                name=row.name,
                color=row.color,
                days_done=row.days_done,
                days_missed=row.days_missed,
                mood_when_done=mood_done,
                mood_when_missed=mood_missed,
                delta=round(mood_done - mood_missed, 2) if both_sides else None,
            )
        )
    impacts.sort(key=lambda i: (i.delta is None, -(i.delta or 0)))
    return impacts


async def weekday_mood(db: AsyncSession, user_id: UUID, start: date, end: date) -> list[WeekdayMood]:
    weekday = _weekday(db).label("weekday")
    rows = await db.execute(
        select(
            weekday,
            func.avg(CheckIn.mood_score).label("avg_mood"),
            func.avg(CheckIn.energy_score).label("avg_energy"),
            func.count(CheckIn.id).label("checkins"),
        )
        .where(CheckIn.user_id == user_id, CheckIn.checkin_date.between(start, end))
        .group_by(weekday)
    )
    by_day = {int(row.weekday): row for row in rows}
    return [
        WeekdayMood(
            weekday=index,
            label=label,
            avg_mood=_round(by_day[index].avg_mood) if index in by_day else None,
            avg_energy=_round(by_day[index].avg_energy) if index in by_day else None,
            checkins=by_day[index].checkins if index in by_day else 0,
        )
        for index, label in enumerate(WEEKDAYS)
    ]


async def mood_distribution(db: AsyncSession, user_id: UUID, start: date, end: date) -> list[MoodBucket]:
    rows = await db.execute(
        select(CheckIn.mood_score, func.count(CheckIn.id).label("checkins"))
        .where(CheckIn.user_id == user_id, CheckIn.checkin_date.between(start, end))
        .group_by(CheckIn.mood_score)
    )
    counts = {row.mood_score: row.checkins for row in rows}
    return [MoodBucket(score=score, count=counts.get(score, 0)) for score in range(1, 6)]


async def tag_mood(db: AsyncSession, user_id: UUID, start: date, end: date, limit: int = 8) -> list[TagMood]:
    """Average mood on the days each tag was written about.

    LEFT JOIN to checkins: an entry on a day without a check-in still counts as an
    entry, it just adds nothing to the mood average.
    """
    entry_day = func.date(JournalEntry.created_at)
    entries = func.count(func.distinct(JournalEntry.id))
    rows = await db.execute(
        select(Tag.name, Tag.color, entries.label("entries"), func.avg(CheckIn.mood_score).label("avg_mood"))
        .select_from(Tag)
        .join(EntryTag, EntryTag.tag_id == Tag.id)
        .join(JournalEntry, JournalEntry.id == EntryTag.entry_id)
        .outerjoin(CheckIn, (CheckIn.user_id == Tag.user_id) & (CheckIn.checkin_date == entry_day))
        .where(Tag.user_id == user_id, entry_day.between(start, end))
        .group_by(Tag.id, Tag.name, Tag.color)
        .order_by(entries.desc(), Tag.name)
        .limit(limit)
    )
    return [
        TagMood(name=r.name, color=r.color, entries=r.entries, avg_mood=_round(r.avg_mood))
        for r in rows
    ]


def _headline(impacts: list[HabitMoodImpact], weekdays: list[WeekdayMood]) -> str | None:
    """The strongest signal as one sentence, or None when the data is too thin."""
    strong = [
        i
        for i in impacts
        if i.delta is not None
        and i.days_done >= MIN_DAYS_FOR_SIGNAL
        and i.days_missed >= MIN_DAYS_FOR_SIGNAL
    ]
    if strong:
        best = max(strong, key=lambda i: abs(i.delta))
        if abs(best.delta) >= 0.3:
            direction = "higher" if best.delta > 0 else "lower"
            return f"Your mood runs {abs(best.delta):.1f} points {direction} on days you keep “{best.name}”."

    rated = [w for w in weekdays if w.avg_mood is not None and w.checkins >= 2]
    if len(rated) >= 3:
        best = max(rated, key=lambda w: w.avg_mood)
        worst = min(rated, key=lambda w: w.avg_mood)
        if best.avg_mood - worst.avg_mood >= 0.4:
            return f"{best.label}s read best for you; {worst.label}s are the hardest."
    return None


async def build_summary(db: AsyncSession, user_id: UUID, days: int = 30) -> InsightsSummary:
    end = date.today()
    start = end - timedelta(days=days - 1)
    impacts = await habit_mood_impact(db, user_id, start, end)
    weekdays = await weekday_mood(db, user_id, start, end)
    rated = [w for w in weekdays if w.avg_mood is not None and w.checkins >= 2]
    return InsightsSummary(
        range_days=days,
        habit_impact=impacts,
        weekday=weekdays,
        mood_distribution=await mood_distribution(db, user_id, start, end),
        tag_mood=await tag_mood(db, user_id, start, end),
        best_weekday=max(rated, key=lambda w: w.avg_mood).label if rated else None,
        hardest_weekday=min(rated, key=lambda w: w.avg_mood).label if rated else None,
        headline=_headline(impacts, weekdays),
    )
