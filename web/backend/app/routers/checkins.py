from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.wellness import CheckInCreate, CheckInRead, CheckInUpdate, StreakRead
from app.services import checkin_service

router = APIRouter(prefix="/checkins", tags=["Check-ins"])


@router.get("", response_model=APIResponse[list[CheckInRead]])
async def list_checkins(
    start: date | None = None,
    end: date | None = None,
    days: int = Query(30, ge=1, le=365, description="Used when start and end are omitted"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if start and end:
        checkins = await checkin_service.list_range(db, user.id, start, end)
    else:
        checkins = await checkin_service.list_recent(db, user.id, days)
    return APIResponse(data=checkins)


@router.get("/today", response_model=APIResponse[CheckInRead | None])
async def get_today(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await checkin_service.get_by_date(db, user.id, date.today()))


@router.get("/streak", response_model=APIResponse[StreakRead])
async def get_streak(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await checkin_service.streak(db, user.id))


@router.post("", response_model=APIResponse[CheckInRead])
async def save_checkin(
    body: CheckInCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await checkin_service.create_or_update(db, user.id, body))


@router.patch("/{checkin_id}", response_model=APIResponse[CheckInRead])
async def update_checkin(
    checkin_id: UUID,
    body: CheckInUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await checkin_service.update(db, user.id, checkin_id, body))


@router.delete("/{checkin_id}", response_model=APIResponse)
async def delete_checkin(
    checkin_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await checkin_service.delete(db, user.id, checkin_id)
    return APIResponse(message="Check-in deleted")
