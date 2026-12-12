from datetime import date, timedelta
from typing import Iterable


def current_streak(days: Iterable[date], today: date | None = None) -> int:
    """Consecutive days ending today, or yesterday if today is not done yet."""
    today = today or date.today()
    done = set(days)
    cursor = today if today in done else today - timedelta(days=1)
    streak = 0
    while cursor in done:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def longest_streak(days: Iterable[date]) -> int:
    longest = run = 0
    previous = None
    for day in sorted(set(days)):
        run = run + 1 if previous is not None and day - previous == timedelta(days=1) else 1
        longest = max(longest, run)
        previous = day
    return longest
