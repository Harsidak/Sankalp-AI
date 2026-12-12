import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.exceptions import RateLimitError

WINDOW_SECONDS = 60
MAX_ATTEMPTS = 20

attempts: dict[str, deque[float]] = defaultdict(deque)


def limit_auth_attempts(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    now = time.monotonic()
    recent = attempts[client]
    while recent and now - recent[0] > WINDOW_SECONDS:
        recent.popleft()
    if len(recent) >= MAX_ATTEMPTS:
        raise RateLimitError("Too many attempts. Try again in a minute.")
    recent.append(now)
