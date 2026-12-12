from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.wellness import Habit, HabitLog
from app.schemas.wellness import HabitCreate, HabitLogResult, HabitRead, HabitUpdate
from app.services.streaks import current_streak, longest_streak


def to_read(habit: Habit) -> HabitRead:
    days = [log.completed_date for log in habit.logs]
    today = date.today()
    return HabitRead(
        id=habit.id,
        name=habit.name,
        icon=habit.icon,
        color=habit.color,
        target_per_week=habit.target_per_week,
        is_archived=habit.is_archived,
        created_at=habit.created_at,
        completed_dates=sorted(days),
        current_streak=current_streak(days, today),
        longest_streak=longest_streak(days),
        completed_today=today in days,
    )


async def get_owned(db: AsyncSession, user_id: UUID, habit_id: UUID) -> Habit:
    habit = await db.scalar(select(Habit).where(Habit.id == habit_id, Habit.user_id == user_id))
    if not habit:
        raise NotFoundError("Habit not found")
    return habit


async def list_habits(db: AsyncSession, user_id: UUID, include_archived: bool = False) -> list[Habit]:
    query = select(Habit).where(Habit.user_id == user_id).order_by(Habit.created_at, Habit.name)
    if not include_archived:
        query = query.where(Habit.is_archived.is_(False))
    return list(await db.scalars(query))


async def create(db: AsyncSession, user_id: UUID, data: HabitCreate) -> Habit:
    habit = Habit(user_id=user_id, **data.model_dump())
    db.add(habit)
    await db.flush()
    await db.refresh(habit)
    return habit


async def update(db: AsyncSession, user_id: UUID, habit_id: UUID, data: HabitUpdate) -> Habit:
    habit = await get_owned(db, user_id, habit_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(habit, field, value)
    await db.flush()
    await db.refresh(habit)
    return habit


async def delete(db: AsyncSession, user_id: UUID, habit_id: UUID) -> None:
    await db.delete(await get_owned(db, user_id, habit_id))
    await db.flush()


async def toggle_log(db: AsyncSession, user_id: UUID, habit_id: UUID, day: date | None) -> HabitLogResult:
    """Completion is the presence of a habit_logs row: toggling inserts or deletes it."""
    habit = await get_owned(db, user_id, habit_id)
    day = day or date.today()
    log = await db.scalar(
        select(HabitLog).where(HabitLog.habit_id == habit.id, HabitLog.completed_date == day)
    )
    if log:
        await db.delete(log)
    else:
        db.add(HabitLog(habit_id=habit.id, completed_date=day))
    await db.flush()
    await db.refresh(habit)

    summary = to_read(habit)
    return HabitLogResult(
        habit_id=habit.id,
        completed_date=day,
        completed=log is None,
        current_streak=summary.current_streak,
        longest_streak=summary.longest_streak,
    )
