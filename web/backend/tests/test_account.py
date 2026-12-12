from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.core.exceptions import AuthenticationError, ValidationError
from app.core.security import hash_password
from app.models import CheckIn, EntryTag, Habit, HabitLog, JournalEntry, RefreshToken, Tag, User
from app.schemas.user import DeleteAccountRequest
from app.services import account_service

TODAY = date.today()
PASSWORD = "correct-horse-battery"


def make_user(email: str) -> User:
    return User(email=email, hashed_password=hash_password(PASSWORD))


@pytest.fixture
async def user(db_session) -> User:
    """An account with one row in every table that hangs off users."""
    u = make_user("account@test.dev")
    u.full_name = "Account Holder"
    db_session.add(u)
    await db_session.flush()

    tag = Tag(user_id=u.id, name="work")
    habit = Habit(user_id=u.id, name="Walk", target_per_week=5)
    created = datetime.combine(TODAY, datetime.min.time(), tzinfo=timezone.utc)
    db_session.add_all(
        [
            CheckIn(user_id=u.id, checkin_date=TODAY, mood_score=4, energy_score=3, note="ok"),
            tag,
            habit,
            JournalEntry(user_id=u.id, title="Day one", content="Testing.", created_at=created, tags=[tag]),
            RefreshToken(
                user_id=u.id,
                token_hash="a-hash",
                expires_at=datetime.now(timezone.utc) + timedelta(days=7),
            ),
        ]
    )
    await db_session.flush()
    db_session.add(HabitLog(habit_id=habit.id, completed_date=TODAY))
    await db_session.flush()
    return u


async def test_export_carries_every_table(db_session, user):
    export = await account_service.export_account(db_session, user)

    assert export.email == "account@test.dev"
    assert export.full_name == "Account Holder"
    assert len(export.checkins) == len(export.journal_entries) == len(export.habits) == len(export.tags) == 1


async def test_export_resolves_tags_and_logs_to_values(db_session, user):
    export = await account_service.export_account(db_session, user)

    assert export.journal_entries[0].tags == ["work"]
    assert export.habits[0].completed_dates == [TODAY]


async def test_export_counts_include_the_join_tables(db_session, user):
    export = await account_service.export_account(db_session, user)

    assert export.counts["entry_tags"] == 1
    assert export.counts["habit_logs"] == 1


async def test_export_of_an_empty_account(db_session):
    fresh = make_user("empty@test.dev")
    db_session.add(fresh)
    await db_session.flush()

    export = await account_service.export_account(db_session, fresh)

    assert export.checkins == [] and export.journal_entries == []
    assert all(count == 0 for count in export.counts.values())


async def test_export_excludes_other_users(db_session, user):
    other = make_user("stranger@test.dev")
    db_session.add(other)
    await db_session.flush()
    db_session.add(CheckIn(user_id=other.id, checkin_date=TODAY, mood_score=1, energy_score=1))
    await db_session.flush()

    export = await account_service.export_account(db_session, user)

    assert [c.mood_score for c in export.checkins] == [4]


@pytest.mark.parametrize(
    ("password", "confirm", "error"),
    [(PASSWORD, "delete", ValidationError), ("wrong", "DELETE", AuthenticationError)],
)
async def test_delete_requires_phrase_and_password(db_session, user, password, confirm, error):
    with pytest.raises(error):
        await account_service.delete_account(
            db_session, user, DeleteAccountRequest(password=password, confirm=confirm)
        )
    assert await db_session.get(User, user.id) is not None


async def test_delete_reports_what_was_removed(db_session, user):
    removed = await account_service.delete_account(
        db_session, user, DeleteAccountRequest(password=PASSWORD, confirm="DELETE")
    )

    assert await db_session.get(User, user.id) is None
    assert removed == {
        "checkins": 1,
        "journal_entries": 1,
        "tags": 1,
        "habits": 1,
        "habit_logs": 1,
        "entry_tags": 1,
        "refresh_tokens": 1,
    }


async def test_delete_cascades_to_every_dependent_table(db_session, user):
    """One DELETE on users empties every table below it: the database enforces it, not the service."""
    await account_service.delete_account(
        db_session, user, DeleteAccountRequest(password=PASSWORD, confirm="DELETE")
    )

    for model in (CheckIn, JournalEntry, Tag, Habit, HabitLog, EntryTag, RefreshToken):
        assert await db_session.scalar(select(func.count()).select_from(model)) == 0, model.__tablename__


async def test_delete_leaves_other_accounts_untouched(db_session, user):
    survivor = make_user("survivor@test.dev")
    db_session.add(survivor)
    await db_session.flush()
    db_session.add(CheckIn(user_id=survivor.id, checkin_date=TODAY, mood_score=5, energy_score=5))
    await db_session.flush()

    await account_service.delete_account(
        db_session, user, DeleteAccountRequest(password=PASSWORD, confirm="DELETE")
    )

    remaining = (await db_session.scalars(select(CheckIn))).all()
    assert [c.user_id for c in remaining] == [survivor.id]
