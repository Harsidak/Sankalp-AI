from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.wellness import EntryTag, JournalEntry, Tag
from app.schemas.wellness import JournalCreate, JournalUpdate


async def get_owned(db: AsyncSession, user_id: UUID, entry_id: UUID) -> JournalEntry:
    entry = await db.scalar(
        select(JournalEntry).where(JournalEntry.id == entry_id, JournalEntry.user_id == user_id)
    )
    if not entry:
        raise NotFoundError("Journal entry not found")
    return entry


async def list_entries(
    db: AsyncSession,
    user_id: UUID,
    search: str | None = None,
    tag_ids: list[UUID] | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[JournalEntry], int]:
    """Newest first. Several tag_ids match entries carrying any of them."""
    filters = [JournalEntry.user_id == user_id]
    if search:
        # LIKE rather than FULLTEXT: MySQL's natural-language mode ignores short
        # words such as "sad" or "ok", which are exactly what people search for.
        pattern = f"%{search.strip()}%"
        filters.append(or_(JournalEntry.title.like(pattern), JournalEntry.content.like(pattern)))
    if tag_ids:
        filters.append(JournalEntry.id.in_(select(EntryTag.entry_id).where(EntryTag.tag_id.in_(tag_ids))))

    total = await db.scalar(select(func.count()).select_from(JournalEntry).where(*filters))
    entries = await db.scalars(
        select(JournalEntry)
        .where(*filters)
        .order_by(JournalEntry.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(entries), total


async def _owned_tags(db: AsyncSession, user_id: UUID, tag_ids: list[UUID]) -> list[Tag]:
    """Tag ids the user does not own are dropped, so a stale id never fails a save."""
    if not tag_ids:
        return []
    return list(await db.scalars(select(Tag).where(Tag.user_id == user_id, Tag.id.in_(tag_ids))))


async def create(db: AsyncSession, user_id: UUID, data: JournalCreate) -> JournalEntry:
    entry = JournalEntry(user_id=user_id, title=data.title or "Untitled", content=data.content)
    entry.tags = await _owned_tags(db, user_id, data.tag_ids)
    db.add(entry)
    await db.flush()
    await db.refresh(entry)
    return entry


async def update(db: AsyncSession, user_id: UUID, entry_id: UUID, data: JournalUpdate) -> JournalEntry:
    """tag_ids, when present, replaces the whole tag set."""
    entry = await get_owned(db, user_id, entry_id)
    changes = data.model_dump(exclude_unset=True)
    if "tag_ids" in changes:
        entry.tags = await _owned_tags(db, user_id, changes.pop("tag_ids") or [])
    for field, value in changes.items():
        setattr(entry, field, value)
    await db.flush()
    await db.refresh(entry)
    return entry


async def delete(db: AsyncSession, user_id: UUID, entry_id: UUID) -> None:
    await db.delete(await get_owned(db, user_id, entry_id))
    await db.flush()
