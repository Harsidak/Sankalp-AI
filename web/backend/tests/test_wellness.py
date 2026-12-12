from datetime import date, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.exceptions import ConflictError, NotFoundError
from app.models import User
from app.schemas.wellness import CheckInCreate, HabitCreate, HabitUpdate, JournalCreate, JournalUpdate, TagCreate
from app.services import checkin_service, dashboard_service, habit_service, journal_service, tag_service
from app.services.streaks import current_streak, longest_streak

TODAY = date.today()


def days_ago(*offsets: int) -> list[date]:
    return [TODAY - timedelta(days=d) for d in offsets]


@pytest.fixture
async def user(db_session) -> User:
    u = User(email="wellness@test.dev", hashed_password="x")
    db_session.add(u)
    await db_session.flush()
    return u


async def make_tag(db_session, user, name: str):
    return await tag_service.create(db_session, user.id, TagCreate(name=name))


async def make_entry(db_session, user, *tags, title="t", content="c"):
    return await journal_service.create(
        db_session, user.id, JournalCreate(title=title, content=content, tag_ids=[t.id for t in tags])
    )


@pytest.mark.parametrize(
    ("days", "current", "longest"),
    [
        ([], 0, 0),
        (days_ago(0, 1, 2, 3), 4, 4),
        (days_ago(1, 2, 3), 3, 3),
        (days_ago(2, 3, 4), 0, 3),
        (days_ago(0, 1, 2, 5, 6, 7, 8), 3, 4),
        (days_ago(0, 0, 1), 2, 2),
    ],
    ids=["empty", "through-today", "yesterday-anchors", "broken", "longest-in-past", "duplicates"],
)
def test_streaks(days, current, longest):
    assert current_streak(days, TODAY) == current
    assert longest_streak(days) == longest


async def test_same_day_checkin_updates_instead_of_duplicating(db_session, user):
    await checkin_service.create_or_update(db_session, user.id, CheckInCreate(mood_score=4, energy_score=3))
    updated = await checkin_service.create_or_update(db_session, user.id, CheckInCreate(mood_score=2, energy_score=2))

    rows = await checkin_service.list_recent(db_session, user.id, days=7)
    assert len(rows) == 1
    assert updated.mood_score == 2


async def test_list_range_is_inclusive_and_ordered(db_session, user):
    for offset in (3, 1, 2):
        await checkin_service.create_or_update(
            db_session, user.id, CheckInCreate(mood_score=3, energy_score=3, checkin_date=days_ago(offset)[0])
        )

    rows = await checkin_service.list_range(db_session, user.id, *days_ago(3, 1))
    assert [r.checkin_date for r in rows] == days_ago(3, 2, 1)


async def test_checkin_streak(db_session, user):
    for day in days_ago(1, 2, 5):
        await checkin_service.create_or_update(
            db_session, user.id, CheckInCreate(mood_score=3, energy_score=3, checkin_date=day)
        )

    streak = await checkin_service.streak(db_session, user.id)
    assert (streak.current_streak, streak.longest_streak, streak.checked_in_today) == (2, 2, False)


@pytest.mark.parametrize(
    "fields",
    [
        {"mood_score": 0, "energy_score": 3},
        {"mood_score": 6, "energy_score": 3},
        {"mood_score": 3, "energy_score": 3, "checkin_date": TODAY + timedelta(days=1)},
    ],
)
def test_invalid_checkins_are_rejected(fields):
    with pytest.raises(ValidationError):
        CheckInCreate(**fields)


async def test_tag_names_are_normalized(db_session, user):
    assert (await make_tag(db_session, user, "  Study  ")).name == "study"


async def test_duplicate_tag_name_is_rejected(db_session, user):
    await make_tag(db_session, user, "study")
    with pytest.raises(ConflictError):
        await make_tag(db_session, user, "STUDY")


async def test_tag_counts_include_unused_tags(db_session, user):
    used = await make_tag(db_session, user, "used")
    await make_tag(db_session, user, "unused")
    await make_entry(db_session, user, used)

    tags = await tag_service.list_with_counts(db_session, user.id)
    assert {t.name: t.entry_count for t in tags} == {"used": 1, "unused": 0}


async def test_update_replaces_the_whole_tag_set(db_session, user):
    a, b = await make_tag(db_session, user, "a"), await make_tag(db_session, user, "b")
    entry = await make_entry(db_session, user, a, b)
    assert {t.name for t in entry.tags} == {"a", "b"}

    entry = await journal_service.update(db_session, user.id, entry.id, JournalUpdate(tag_ids=[a.id]))
    assert [t.name for t in entry.tags] == ["a"]


async def test_omitting_tag_ids_leaves_tags_alone(db_session, user):
    entry = await make_entry(db_session, user, await make_tag(db_session, user, "a"))

    entry = await journal_service.update(db_session, user.id, entry.id, JournalUpdate(title="renamed"))
    assert entry.title == "renamed"
    assert [t.name for t in entry.tags] == ["a"]


async def test_tags_the_user_does_not_own_are_ignored(db_session, user):
    other = User(email="other@test.dev", hashed_password="x")
    db_session.add(other)
    await db_session.flush()
    foreign = await make_tag(db_session, other, "theirs")

    entry = await journal_service.create(
        db_session, user.id, JournalCreate(title="t", content="c", tag_ids=[foreign.id, uuid4()])
    )
    assert entry.tags == []


async def test_search_matches_title_and_content(db_session, user):
    await make_entry(db_session, user, title="Lab day", content="the join clicked")
    await make_entry(db_session, user, title="Quiet", content="cooked properly")

    totals = [
        (await journal_service.list_entries(db_session, user.id, search=term))[1]
        for term in ("join", "Quiet", "zzz")
    ]
    assert totals == [1, 1, 0]


async def test_tag_filter_matches_any_of_the_given_tags(db_session, user):
    a, b = await make_tag(db_session, user, "a"), await make_tag(db_session, user, "b")
    await make_entry(db_session, user, a)
    await make_entry(db_session, user, b)
    await make_entry(db_session, user)

    _, total = await journal_service.list_entries(db_session, user.id, tag_ids=[a.id, b.id])
    assert total == 2


async def test_users_cannot_read_each_others_entries(db_session, user):
    other = User(email="other@test.dev", hashed_password="x")
    db_session.add(other)
    await db_session.flush()
    entry = await make_entry(db_session, other)

    with pytest.raises(NotFoundError):
        await journal_service.get_owned(db_session, user.id, entry.id)


async def test_deleting_a_tag_keeps_the_entry(db_session, user):
    tag = await make_tag(db_session, user, "a")
    entry = await make_entry(db_session, user, tag)

    await tag_service.delete(db_session, user.id, tag.id)

    assert (await journal_service.get_owned(db_session, user.id, entry.id)).tags == []


async def test_toggle_marks_then_unmarks_a_day(db_session, user):
    habit = await habit_service.create(db_session, user.id, HabitCreate(name="Walk"))

    assert (await habit_service.toggle_log(db_session, user.id, habit.id, None)).completed is True
    assert (await habit_service.toggle_log(db_session, user.id, habit.id, None)).completed is False
    assert (await habit_service.get_owned(db_session, user.id, habit.id)).logs == []


async def test_habit_summary_reports_streaks(db_session, user):
    habit = await habit_service.create(db_session, user.id, HabitCreate(name="Read"))
    for day in days_ago(0, 1, 2):
        result = await habit_service.toggle_log(db_session, user.id, habit.id, day)

    assert result.current_streak == 3
    summary = habit_service.to_read(await habit_service.get_owned(db_session, user.id, habit.id))
    assert summary.completed_today is True
    assert summary.completed_dates == days_ago(2, 1, 0)


async def test_archived_habits_are_hidden_by_default(db_session, user):
    habit = await habit_service.create(db_session, user.id, HabitCreate(name="Old"))
    await habit_service.update(db_session, user.id, habit.id, HabitUpdate(is_archived=True))

    assert await habit_service.list_habits(db_session, user.id) == []
    assert len(await habit_service.list_habits(db_session, user.id, include_archived=True)) == 1


async def test_mood_trend_leaves_missing_days_null(db_session, user):
    await checkin_service.create_or_update(db_session, user.id, CheckInCreate(mood_score=4, energy_score=4))

    summary = await dashboard_service.build_summary(db_session, user.id, days=30)
    assert len(summary.mood_trend) == 30
    assert [p.mood for p in summary.mood_trend].count(None) == 29
    assert summary.mood_trend[-1].mood == 4.0


async def test_summary_counts_and_averages(db_session, user):
    for offset, mood in enumerate([2, 4]):
        await checkin_service.create_or_update(
            db_session, user.id, CheckInCreate(mood_score=mood, energy_score=3, checkin_date=days_ago(offset)[0])
        )
    await make_entry(db_session, user)

    summary = await dashboard_service.build_summary(db_session, user.id, days=30)
    assert (summary.checkin_count, summary.average_mood, summary.journal_count) == (2, 3.0, 1)


async def test_habits_with_no_completions_still_appear(db_session, user):
    await habit_service.create(db_session, user.id, HabitCreate(name="Never done"))

    summary = await dashboard_service.build_summary(db_session, user.id, days=30)
    assert [(h.name, h.completions) for h in summary.habit_completions] == [("Never done", 0)]


async def test_empty_account_produces_an_empty_summary(db_session, user):
    summary = await dashboard_service.build_summary(db_session, user.id, days=30)
    assert summary.average_mood is None
    assert summary.checkin_count == 0
    assert summary.top_tags == []
    assert summary.longest_active_streak == 0
