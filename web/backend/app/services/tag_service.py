from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.wellness import EntryTag, Tag
from app.schemas.wellness import TagCreate, TagUpdate, TagWithCount


async def _get_owned(db: AsyncSession, user_id: UUID, tag_id: UUID, *options) -> Tag:
    tag = await db.scalar(select(Tag).where(Tag.id == tag_id, Tag.user_id == user_id).options(*options))
    if not tag:
        raise NotFoundError("Tag not found")
    return tag


async def _ensure_unique_name(db: AsyncSession, user_id: UUID, name: str) -> None:
    if await db.scalar(select(Tag.id).where(Tag.user_id == user_id, Tag.name == name)):
        raise ConflictError(f"You already have a tag named '{name}'")


async def list_with_counts(db: AsyncSession, user_id: UUID) -> list[TagWithCount]:
    entry_count = func.count(EntryTag.entry_id)
    rows = await db.execute(
        select(Tag, entry_count)
        .outerjoin(EntryTag, EntryTag.tag_id == Tag.id)
        .where(Tag.user_id == user_id)
        .group_by(Tag.id)
        .order_by(entry_count.desc(), Tag.name)
    )
    return [
        TagWithCount(id=tag.id, name=tag.name, color=tag.color, entry_count=count)
        for tag, count in rows
    ]


async def create(db: AsyncSession, user_id: UUID, data: TagCreate) -> Tag:
    await _ensure_unique_name(db, user_id, data.name)
    tag = Tag(user_id=user_id, name=data.name, color=data.color)
    db.add(tag)
    await db.flush()
    return tag


async def update(db: AsyncSession, user_id: UUID, tag_id: UUID, data: TagUpdate) -> Tag:
    tag = await _get_owned(db, user_id, tag_id)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("name") and changes["name"] != tag.name:
        await _ensure_unique_name(db, user_id, changes["name"])
    for field, value in changes.items():
        setattr(tag, field, value)
    await db.flush()
    return tag


async def delete(db: AsyncSession, user_id: UUID, tag_id: UUID) -> None:
    """Entries stay; they only lose the tag.

    The database cascade removes the entry_tags rows, but cannot update collections
    already loaded in this session, so the tag is detached from them explicitly.
    """
    tag = await _get_owned(db, user_id, tag_id, selectinload(Tag.entries))
    for entry in list(tag.entries):
        entry.tags.remove(tag)
    await db.delete(tag)
    await db.flush()
