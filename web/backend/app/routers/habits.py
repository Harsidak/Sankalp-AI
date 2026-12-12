from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.wellness import HabitCreate, HabitLogResult, HabitLogToggle, HabitRead, HabitUpdate
from app.services import habit_service

router = APIRouter(prefix="/habits", tags=["Habits"])


@router.get("", response_model=APIResponse[list[HabitRead]])
async def list_habits(
    include_archived: bool = False,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    habits = await habit_service.list_habits(db, user.id, include_archived)
    return APIResponse(data=[habit_service.to_read(h) for h in habits])


@router.get("/{habit_id}", response_model=APIResponse[HabitRead])
async def get_habit(habit_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=habit_service.to_read(await habit_service.get_owned(db, user.id, habit_id)))


@router.post("", response_model=APIResponse[HabitRead], status_code=201)
async def create_habit(body: HabitCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=habit_service.to_read(await habit_service.create(db, user.id, body)))


@router.patch("/{habit_id}", response_model=APIResponse[HabitRead])
async def update_habit(
    habit_id: UUID,
    body: HabitUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=habit_service.to_read(await habit_service.update(db, user.id, habit_id, body)))


@router.delete("/{habit_id}", response_model=APIResponse)
async def delete_habit(habit_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await habit_service.delete(db, user.id, habit_id)
    return APIResponse(message="Habit deleted")


@router.post("/{habit_id}/log", response_model=APIResponse[HabitLogResult])
async def toggle_log(
    habit_id: UUID,
    body: HabitLogToggle,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await habit_service.toggle_log(db, user.id, habit_id, body.completed_date))
