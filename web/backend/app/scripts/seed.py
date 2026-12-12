"""Builds the demo account with 60 days of history. Safe to re-run.

    python -m app.scripts.seed
"""

import asyncio
import math
import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import delete, select

from app.core.database import SessionLocal, create_tables, engine
from app.core.security import hash_password
from app.models import CheckIn, Habit, HabitLog, JournalEntry, Tag, User

DEMO_EMAIL = "demo@sankalp.app"
DEMO_PASSWORD = "demo1234"
DAYS = 60

TAGS = [
    ("study", "#6366f1"),
    ("family", "#ec4899"),
    ("sleep", "#8b5cf6"),
    ("exercise", "#10b981"),
    ("stress", "#f59e0b"),
    ("friends", "#06b6d4"),
    ("gratitude", "#84cc16"),
]

# (name, icon, colour, weekly target, how often it is kept, mood lift on days it is kept)
HABITS = [
    ("Sleep by 11pm", "moon", "#8b5cf6", 7, 0.60, 0.5),
    ("Walk 20 minutes", "activity", "#10b981", 5, 0.55, 0.6),
    ("Read 10 pages", "book", "#6366f1", 5, 0.50, 0.2),
    ("Drink 2L water", "droplet", "#06b6d4", 7, 0.70, 0.1),
    ("No phone in bed", "phone-off", "#f59e0b", 6, 0.40, 0.3),
]

ENTRIES = [
    ("Long lab day", "Spent six hours on the DBMS assignment. Frustrating for most of it, then the join finally clicked and it felt worth it.", ["study", "stress"]),
    ("Called home", "Mum asked about the project. Explained the whole thing and she pretended to follow. Felt lighter afterwards.", ["family", "gratitude"]),
    ("Bad night", "Woke up around 3 and could not get back to sleep. Everything felt heavier today because of it.", ["sleep", "stress"]),
    ("Ran in the morning", "Cold but clear. Did the long loop for the first time in weeks and did not stop once.", ["exercise"]),
    ("Coffee with A", "We talked for two hours. I did not realise how much I needed that until I was walking back.", ["friends", "gratitude"]),
    ("Deadline creeping", "Three things due next week and I keep opening the easiest one. Need to just start the hard one.", ["study", "stress"]),
    ("Small win", "Fixed the bug that had been bothering me since Tuesday. It was a typo. Of course it was.", ["study"]),
    ("Quiet Sunday", "Did almost nothing on purpose. Cooked properly instead of eating at the desk.", ["gratitude"]),
    ("Skipped the gym again", "Third time this week. Not going to spiral about it, just going to go tomorrow.", ["exercise", "stress"]),
    ("Good sleep finally", "Eight hours straight. Woke up before the alarm and everything was easier.", ["sleep", "gratitude"]),
    ("Group project friction", "Nobody had done their part. Said something about it, which I usually avoid doing.", ["study", "stress", "friends"]),
    ("Walk after dinner", "Went out at nine when it was cool. Thought about nothing in particular, which was the point.", ["exercise", "sleep"]),
    ("Dad's birthday", "Everyone on the call at once, all talking over each other. It was chaos and it was good.", ["family", "gratitude"]),
    ("Overthinking again", "Replayed a two-minute conversation for an hour. Trying to notice when I start doing that.", ["stress"]),
    ("Back on track", "Two solid study blocks, no phone. Proof that the mornings work better than the nights.", ["study"]),
    ("Rainy and slow", "Low energy all day and did not fight it. Read on the sofa instead.", ["sleep"]),
    ("Cooked for friends", "Made way too much food. Everyone stayed until midnight.", ["friends", "gratitude"]),
    ("Presentation done", "Nervous beforehand, fine during, relieved after. The usual sequence.", ["study"]),
]

# (days ago, title, body, tags): one entry for each of the last 7 days.
RECENT_ENTRIES = [
    (6, "Week kickoff", "Set three goals for the week and wrote them where I'll actually see them. Ambitious but not crazy.", ["study", "gratitude"]),
    (5, "Gym in the morning", "First early session in a while. Legs are going to hate me tomorrow but worth it.", ["exercise"]),
    (4, "Slow afternoon", "Meetings ran long and focus never really showed up. Rescheduled the harder task for tomorrow.", ["study", "stress"]),
    (3, "Dinner with friends", "Did not plan on staying out but the conversation kept going. Good kind of tired.", ["friends", "gratitude"]),
    (2, "Caught up on sleep", "Went to bed early for once. Woke up before the alarm, which almost never happens.", ["sleep"]),
    (1, "Focused block", "Two hours, phone in the other room, actually finished what I sat down to do.", ["study"]),
    (0, "Today", "Steady day overall. Logging this before it slips - small things add up more than I give them credit for.", ["gratitude"]),
]


def mood_for(day_index: int, lift: float, rng: random.Random) -> tuple[int, int]:
    """A weekly rhythm, a slow upward drift, the day's habits and some noise, clamped to 1-5."""
    weekly = math.sin(day_index / 7 * 2 * math.pi)
    drift = day_index / DAYS
    mood = 3.1 + 0.55 * weekly + 0.7 * drift + lift + rng.gauss(0, 0.55)
    energy = mood + rng.gauss(-0.15, 0.5)
    return max(1, min(5, round(mood))), max(1, min(5, round(energy)))


def at_random_hour(day: date, rng: random.Random) -> datetime:
    return datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc).replace(hour=rng.randint(8, 22))


async def seed() -> None:
    rng = random.Random(20260831)
    await create_tables()

    async with SessionLocal() as db:
        user = await db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if user:
            # habit_logs and entry_tags follow through ON DELETE CASCADE.
            for model in (CheckIn, JournalEntry, Tag, Habit):
                await db.execute(delete(model).where(model.user_id == user.id))
        else:
            user = User(email=DEMO_EMAIL, hashed_password=hash_password(DEMO_PASSWORD), full_name="Demo User")
            db.add(user)
            await db.flush()

        today = date.today()
        start = today - timedelta(days=DAYS - 1)

        tags = {name: Tag(user_id=user.id, name=name, color=color) for name, color in TAGS}
        db.add_all(tags.values())

        # Habits are decided first so that the days they were kept can lift that day's mood.
        # They also get easier to keep over time, which produces visible streaks.
        kept = {
            name: [rng.random() < min(rate * (0.8 + 0.4 * i / DAYS), 0.92) for i in range(DAYS)]
            for name, *_, rate, _ in HABITS
        }
        lifts = [sum(effect for name, *_, effect in HABITS if kept[name][i]) for i in range(DAYS)]
        average_lift = sum(lifts) / DAYS

        checkins = 0
        for i in range(DAYS):
            # About one day in seven is skipped, except in the most recent week.
            if i < DAYS - 7 and rng.random() < 0.14:
                continue
            mood, energy = mood_for(i, lifts[i] - average_lift, rng)
            checkins += 1
            db.add(
                CheckIn(
                    user_id=user.id,
                    checkin_date=start + timedelta(days=i),
                    mood_score=mood,
                    energy_score=energy,
                )
            )

        entry_offsets = sorted(rng.sample(range(DAYS - 7), k=len(ENTRIES)))
        dated_entries = [(start + timedelta(days=o), *entry) for o, entry in zip(entry_offsets, ENTRIES)]
        dated_entries += [(today - timedelta(days=ago), *entry) for ago, *entry in RECENT_ENTRIES]
        for day, title, body, tag_names in dated_entries:
            created = at_random_hour(day, rng)
            db.add(
                JournalEntry(
                    user_id=user.id,
                    title=title,
                    content=body,
                    created_at=created,
                    updated_at=created,
                    tags=[tags[name] for name in tag_names],
                )
            )

        for name, icon, color, target, _, _ in HABITS:
            # Backdated to match its history: insights measure a habit from when tracking began.
            habit = Habit(
                user_id=user.id,
                name=name,
                icon=icon,
                color=color,
                target_per_week=target,
                created_at=datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc),
            )
            db.add(habit)
            await db.flush()
            db.add_all(
                HabitLog(habit_id=habit.id, completed_date=start + timedelta(days=i))
                for i in range(DAYS)
                if kept[name][i]
            )

        await db.commit()

    await engine.dispose()
    print(
        f"Seeded {checkins} check-ins, {len(dated_entries)} journal entries, {len(TAGS)} tags, "
        f"{len(HABITS)} habits and {sum(map(sum, kept.values()))} habit logs.\nLog in with {DEMO_EMAIL} / {DEMO_PASSWORD}"
    )


if __name__ == "__main__":
    asyncio.run(seed())
