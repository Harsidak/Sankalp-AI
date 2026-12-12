from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.wellness import CheckIn
from app.schemas.wellness import CheckInCreate, CheckInUpdate, StreakRead
from app.services.streaks import current_streak, longest_streak


async def get_by_date(db: AsyncSession, user_id: UUID, day: date) -> CheckIn | None:
    return await db.scalar(
        select(CheckIn).where(CheckIn.user_id == user_id, CheckIn.checkin_date == day)
    )


async def list_range(db: AsyncSession, user_id: UUID, start: date, end: date) -> list[CheckIn]:
    result = await db.scalars(
        select(CheckIn)
        .where(CheckIn.user_id == user_id, CheckIn.checkin_date.between(start, end))
        .order_by(CheckIn.checkin_date)
    )
    return list(result)


async def list_recent(db: AsyncSession, user_id: UUID, days: int) -> list[CheckIn]:
    today = date.today()
    return await list_range(db, user_id, today - timedelta(days=days - 1), today)


async def create_or_update(db: AsyncSession, user_id: UUID, data: CheckInCreate) -> CheckIn:
    """One check-in per day: posting again for the same day overwrites it."""
    day = data.checkin_date or date.today()
    checkin = await get_by_date(db, user_id, day)
    if not checkin:
        checkin = CheckIn(user_id=user_id, checkin_date=day)
        db.add(checkin)
    checkin.mood_score = data.mood_score
    checkin.energy_score = data.energy_score
    checkin.note = data.note
    await db.flush()
    await db.refresh(checkin)
    return checkin


async def _get_owned(db: AsyncSession, user_id: UUID, checkin_id: UUID) -> CheckIn:
    checkin = await db.scalar(
        select(CheckIn).where(CheckIn.id == checkin_id, CheckIn.user_id == user_id)
    )
    if not checkin:
        raise NotFoundError("Check-in not found")
    return checkin


async def update(db: AsyncSession, user_id: UUID, checkin_id: UUID, data: CheckInUpdate) -> CheckIn:
    checkin = await _get_owned(db, user_id, checkin_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(checkin, field, value)
    await db.flush()
    await db.refresh(checkin)
    return checkin


async def delete(db: AsyncSession, user_id: UUID, checkin_id: UUID) -> None:
    await db.delete(await _get_owned(db, user_id, checkin_id))
    await db.flush()


async def streak(db: AsyncSession, user_id: UUID) -> StreakRead:
    days = [c.checkin_date for c in await list_recent(db, user_id, days=365)]
    today = date.today()
    return StreakRead(
        current_streak=current_streak(days, today),
        longest_streak=longest_streak(days),
        checked_in_today=today in days,
    )
