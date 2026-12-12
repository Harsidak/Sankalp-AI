from math import ceil
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse, PaginatedResponse
from app.schemas.wellness import JournalCreate, JournalRead, JournalUpdate
from app.services import journal_service

router = APIRouter(prefix="/journal", tags=["Journal"])


@router.get("", response_model=PaginatedResponse[JournalRead])
async def list_entries(
    search: str | None = None,
    tag_ids: list[UUID] | None = Query(None, description="Repeatable; matches entries with any of the tags"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entries, total = await journal_service.list_entries(
        db, user.id, search, tag_ids, limit=page_size, offset=(page - 1) * page_size
    )
    return PaginatedResponse(
        data=entries,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size),
    )


@router.get("/{entry_id}", response_model=APIResponse[JournalRead])
async def get_entry(entry_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await journal_service.get_owned(db, user.id, entry_id))


@router.post("", response_model=APIResponse[JournalRead], status_code=201)
async def create_entry(
    body: JournalCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await journal_service.create(db, user.id, body))


@router.put("/{entry_id}", response_model=APIResponse[JournalRead])
async def update_entry(
    entry_id: UUID,
    body: JournalUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await journal_service.update(db, user.id, entry_id, body))


@router.delete("/{entry_id}", response_model=APIResponse)
async def delete_entry(entry_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await journal_service.delete(db, user.id, entry_id)
    return APIResponse(message="Entry deleted")
