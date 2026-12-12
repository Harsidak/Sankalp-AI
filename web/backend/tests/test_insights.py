from datetime import date, datetime, timedelta, timezone

import pytest

from app.models import CheckIn, Habit, HabitLog, JournalEntry, Tag, User
from app.services import insights_service

TODAY = date.today()
MONDAY = date(2026, 8, 31)


def midnight(day: date) -> datetime:
    return datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)


@pytest.fixture
async def user(db_session) -> User:
    u = User(email="insights@test.dev", hashed_password="x")
    db_session.add(u)
    await db_session.flush()
    return u


async def add_checkin(db, user, day: date, mood: int, energy: int = 3) -> None:
    db.add(CheckIn(user_id=user.id, checkin_date=day, mood_score=mood, energy_score=energy))
    await db.flush()


async def add_habit(db, user, name: str, created: date) -> Habit:
    habit = Habit(user_id=user.id, name=name, created_at=midnight(created))
    db.add(habit)
    await db.flush()
    return habit


async def add_entry(db, user, tag: Tag, day: date) -> None:
    db.add(JournalEntry(user_id=user.id, title="entry", content="...", created_at=midnight(day), tags=[tag]))
    await db.flush()


async def impact_of_only_habit(db, user, start: date):
    impacts = await insights_service.habit_mood_impact(db, user.id, start, TODAY)
    assert len(impacts) == 1
    return impacts[0]


async def test_habit_impact_splits_mood_by_whether_the_habit_was_kept(db_session, user):
    start = TODAY - timedelta(days=3)
    habit = await add_habit(db_session, user, "Walk", start)
    for offset, mood in enumerate([5, 5, 3, 3]):
        day = start + timedelta(days=offset)
        await add_checkin(db_session, user, day, mood)
        if mood == 5:
            db_session.add(HabitLog(habit_id=habit.id, completed_date=day))
    await db_session.flush()

    impact = await impact_of_only_habit(db_session, user, start)
    assert (impact.days_done, impact.days_missed) == (2, 2)
    assert (impact.mood_when_done, impact.mood_when_missed, impact.delta) == (5.0, 3.0, 2.0)


async def test_habit_impact_counts_only_days_with_a_checkin(db_session, user):
    start = TODAY - timedelta(days=3)
    habit = await add_habit(db_session, user, "Read", start)
    for offset in range(4):
        db_session.add(HabitLog(habit_id=habit.id, completed_date=start + timedelta(days=offset)))
    await add_checkin(db_session, user, start, 4)
    await add_checkin(db_session, user, start + timedelta(days=1), 4)

    impact = await impact_of_only_habit(db_session, user, start)
    assert (impact.days_done, impact.days_missed, impact.mood_when_done) == (2, 0, 4.0)
    assert impact.delta is None  # one-sided evidence is not a correlation


async def test_habit_impact_ignores_days_before_tracking_began(db_session, user):
    start = TODAY - timedelta(days=4)
    for offset in range(5):
        await add_checkin(db_session, user, start + timedelta(days=offset), 3)
    habit = await add_habit(db_session, user, "Meditate", TODAY)
    db_session.add(HabitLog(habit_id=habit.id, completed_date=TODAY))
    await db_session.flush()

    impact = await impact_of_only_habit(db_session, user, start)
    assert (impact.days_done, impact.days_missed) == (1, 0)


async def test_habit_impact_measures_from_a_first_log_older_than_the_habit(db_session, user):
    start = TODAY - timedelta(days=4)
    for offset in range(5):
        await add_checkin(db_session, user, start + timedelta(days=offset), 3)
    habit = await add_habit(db_session, user, "Backfilled", TODAY)
    for offset in (0, 1):
        db_session.add(HabitLog(habit_id=habit.id, completed_date=start + timedelta(days=offset)))
    await db_session.flush()

    impact = await impact_of_only_habit(db_session, user, start)
    assert (impact.days_done, impact.days_missed) == (2, 3)


async def test_habit_impact_excludes_archived_habits(db_session, user):
    start = TODAY - timedelta(days=2)
    habit = await add_habit(db_session, user, "Retired", start)
    habit.is_archived = True
    await add_checkin(db_session, user, start, 3)

    assert await insights_service.habit_mood_impact(db_session, user.id, start, TODAY) == []


async def test_habit_impact_ignores_other_users_checkins(db_session, user):
    start = TODAY - timedelta(days=1)
    other = User(email="stranger@test.dev", hashed_password="x")
    db_session.add(other)
    await db_session.flush()
    await add_checkin(db_session, other, start, 1)
    await add_checkin(db_session, other, TODAY, 1)

    habit = await add_habit(db_session, user, "Mine", start)
    await add_checkin(db_session, user, TODAY, 5)
    db_session.add(HabitLog(habit_id=habit.id, completed_date=TODAY))
    await db_session.flush()

    impact = await impact_of_only_habit(db_session, user, start)
    assert (impact.days_done, impact.days_missed, impact.mood_when_done) == (1, 0, 5.0)


async def test_weekday_returns_all_seven_days_monday_first(db_session, user):
    weekdays = await insights_service.weekday_mood(db_session, user.id, TODAY - timedelta(days=6), TODAY)

    assert [w.label for w in weekdays] == insights_service.WEEKDAYS
    assert all(w.avg_mood is None and w.checkins == 0 for w in weekdays)


async def test_weekday_puts_a_checkin_on_the_right_day(db_session, user):
    await add_checkin(db_session, user, MONDAY, 5, energy=4)
    await add_checkin(db_session, user, MONDAY + timedelta(days=2), 1, energy=2)

    weekdays = await insights_service.weekday_mood(db_session, user.id, MONDAY, MONDAY + timedelta(days=6))
    by_label = {w.label: w for w in weekdays}

    assert (by_label["Monday"].avg_mood, by_label["Monday"].avg_energy, by_label["Monday"].checkins) == (5.0, 4.0, 1)
    assert (by_label["Wednesday"].avg_mood, by_label["Wednesday"].checkins) == (1.0, 1)
    assert by_label["Tuesday"].avg_mood is None


async def test_weekday_averages_repeats_of_the_same_day(db_session, user):
    await add_checkin(db_session, user, MONDAY, 2)
    await add_checkin(db_session, user, MONDAY + timedelta(days=7), 4)

    weekdays = await insights_service.weekday_mood(db_session, user.id, MONDAY, MONDAY + timedelta(days=13))
    assert (weekdays[0].checkins, weekdays[0].avg_mood) == (2, 3.0)


async def test_distribution_reports_every_score(db_session, user):
    start = TODAY - timedelta(days=2)
    for offset, mood in enumerate([3, 3, 5]):
        await add_checkin(db_session, user, start + timedelta(days=offset), mood)

    buckets = await insights_service.mood_distribution(db_session, user.id, start, TODAY)
    assert {b.score: b.count for b in buckets} == {1: 0, 2: 0, 3: 2, 4: 0, 5: 1}


async def test_tag_mood_averages_the_days_a_tag_was_used(db_session, user):
    start = TODAY - timedelta(days=2)
    tag = Tag(user_id=user.id, name="work")
    db_session.add(tag)
    for offset, mood in enumerate([2, 4]):
        day = start + timedelta(days=offset)
        await add_checkin(db_session, user, day, mood)
        await add_entry(db_session, user, tag, day)

    rows = await insights_service.tag_mood(db_session, user.id, start, TODAY)
    assert [(r.name, r.entries, r.avg_mood) for r in rows] == [("work", 2, 3.0)]


async def test_tag_mood_keeps_entries_from_days_without_a_checkin(db_session, user):
    day = TODAY - timedelta(days=1)
    tag = Tag(user_id=user.id, name="quiet")
    db_session.add(tag)
    await add_entry(db_session, user, tag, day)

    rows = await insights_service.tag_mood(db_session, user.id, day, TODAY)
    assert (rows[0].entries, rows[0].avg_mood) == (1, None)


async def test_summary_of_an_empty_account(db_session, user):
    summary = await insights_service.build_summary(db_session, user.id, days=30)

    assert summary.habit_impact == [] and summary.tag_mood == []
    assert (len(summary.weekday), len(summary.mood_distribution)) == (7, 5)
    assert summary.headline is None and summary.best_weekday is None


async def test_headline_names_the_habit_with_the_strongest_effect(db_session, user):
    start = TODAY - timedelta(days=9)
    habit = await add_habit(db_session, user, "Sleep by 11pm", start)
    for offset in range(10):
        day = start + timedelta(days=offset)
        kept = offset % 2 == 0
        await add_checkin(db_session, user, day, 5 if kept else 3)
        if kept:
            db_session.add(HabitLog(habit_id=habit.id, completed_date=day))
    await db_session.flush()

    headline = (await insights_service.build_summary(db_session, user.id, days=10)).headline
    assert "Sleep by 11pm" in headline and "higher" in headline


async def test_headline_stays_silent_when_evidence_is_thin(db_session, user):
    start = TODAY - timedelta(days=3)
    habit = await add_habit(db_session, user, "Barely tracked", start)
    for offset, mood in enumerate([5, 5, 1, 1]):
        day = start + timedelta(days=offset)
        await add_checkin(db_session, user, day, mood)
        if mood == 5:
            db_session.add(HabitLog(habit_id=habit.id, completed_date=day))
    await db_session.flush()

    summary = await insights_service.build_summary(db_session, user.id, days=4)
    assert summary.habit_impact[0].delta == 4.0
    assert summary.headline is None
