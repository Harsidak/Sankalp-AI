from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.wellness import TagCreate, TagRead, TagUpdate, TagWithCount
from app.services import tag_service

router = APIRouter(prefix="/tags", tags=["Tags"])


@router.get("", response_model=APIResponse[list[TagWithCount]])
async def list_tags(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await tag_service.list_with_counts(db, user.id))


@router.post("", response_model=APIResponse[TagRead], status_code=201)
async def create_tag(body: TagCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return APIResponse(data=await tag_service.create(db, user.id, body))


@router.patch("/{tag_id}", response_model=APIResponse[TagRead])
async def update_tag(
    tag_id: UUID,
    body: TagUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return APIResponse(data=await tag_service.update(db, user.id, tag_id, body))


@router.delete("/{tag_id}", response_model=APIResponse)
async def delete_tag(tag_id: UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await tag_service.delete(db, user.id, tag_id)
    return APIResponse(message="Tag deleted")
