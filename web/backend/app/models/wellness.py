import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.types import GUID, utcnow
from app.models.user import MYSQL_OPTS


def user_fk():
    return Column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)


class CheckIn(Base):
    __tablename__ = "checkins"
    __table_args__ = (
        UniqueConstraint("user_id", "checkin_date", name="uq_checkins_user_date"),
        CheckConstraint("mood_score BETWEEN 1 AND 5", name="ck_checkins_mood"),
        CheckConstraint("energy_score BETWEEN 1 AND 5", name="ck_checkins_energy"),
        MYSQL_OPTS,
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = user_fk()
    checkin_date = Column(Date, nullable=False)
    mood_score = Column(SmallInteger, nullable=False)
    energy_score = Column(SmallInteger, nullable=False)
    note = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class JournalEntry(Base):
    __tablename__ = "journal_entries"
    __table_args__ = (Index("ix_journal_user_created", "user_id", "created_at"), MYSQL_OPTS)

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = user_fk()
    title = Column(String(255), nullable=False, default="Untitled")
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    tags = relationship(
        "Tag", secondary="entry_tags", back_populates="entries", order_by="Tag.name", lazy="selectin"
    )


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_tags_user_name"), MYSQL_OPTS)

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = user_fk()
    name = Column(String(50), nullable=False)
    color = Column(String(7), nullable=False, default="#6366f1")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    entries = relationship("JournalEntry", secondary="entry_tags", back_populates="tags")


class EntryTag(Base):
    __tablename__ = "entry_tags"
    __table_args__ = MYSQL_OPTS

    entry_id = Column(GUID(), ForeignKey("journal_entries.id", ondelete="CASCADE"), primary_key=True)
    tag_id = Column(GUID(), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)


class Habit(Base):
    __tablename__ = "habits"
    __table_args__ = (
        Index("ix_habits_user_archived", "user_id", "is_archived"),
        CheckConstraint("target_per_week BETWEEN 1 AND 7", name="ck_habits_target"),
        MYSQL_OPTS,
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = user_fk()
    name = Column(String(100), nullable=False)
    icon = Column(String(50))
    color = Column(String(7), nullable=False, default="#10b981")
    target_per_week = Column(SmallInteger, nullable=False, default=7)
    is_archived = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    logs = relationship(
        "HabitLog",
        cascade="all, delete-orphan",
        order_by="HabitLog.completed_date",
        lazy="selectin",
    )


class HabitLog(Base):
    __tablename__ = "habit_logs"
    __table_args__ = (
        UniqueConstraint("habit_id", "completed_date", name="uq_habit_logs_habit_date"),
        MYSQL_OPTS,
    )

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    habit_id = Column(GUID(), ForeignKey("habits.id", ondelete="CASCADE"), nullable=False)
    completed_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
