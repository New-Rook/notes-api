"""How often each user may call the API, counted in this process's memory."""

import math
import time
import uuid
from collections.abc import Callable

from fastapi import HTTPException

from notes_api.auth import VerifiedUser
from notes_api.owner import OwnerId


class RateLimiter:
    """Allows `limit` requests per user in each window of `window` seconds."""

    def __init__(
        self, limit: int, window: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.limit = limit
        self.window = window
        self.clock = clock
        self._windows: dict[uuid.UUID, tuple[float, int]] = {}

    def check(self, user_id: uuid.UUID) -> float | None:
        """Count one request: None means go ahead, a number is seconds to wait."""
        now = self.clock()
        started, count = self._windows.get(user_id, (now, 0))
        if now - started >= self.window:
            started, count = now, 0
        if count >= self.limit:
            return started + self.window - now
        self._windows[user_id] = (started, count + 1)
        return None

    def reset(self) -> None:
        self._windows.clear()


def count_request(limiter: RateLimiter, user_id: uuid.UUID) -> None:
    """Count one request, or refuse it with a 429 if this user has run out."""
    wait = limiter.check(user_id)
    if wait is not None:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Wait a moment and try again.",
            headers={"Retry-After": str(math.ceil(wait))},
        )


limiter = RateLimiter(limit=60, window=60)
note_creation_limiter = RateLimiter(limit=10, window=60)
account_deletion_limiter = RateLimiter(limit=3, window=60 * 60)


async def rate_limit(owner_id: OwnerId) -> None:
    """For the notes routes, which know the user through OwnerId."""
    count_request(limiter, owner_id)


async def rate_limit_by_token(user: VerifiedUser) -> None:
    """For the /me routes, which read the token directly. Same limiter."""
    count_request(limiter, user.id)


async def rate_limit_by_note_creation(owner_id: OwnerId) -> None:
    """For the POST /notes route."""
    count_request(note_creation_limiter, owner_id)


async def limit_account_deletion(user: VerifiedUser) -> None:
    """For the DELETE /me route."""
    count_request(account_deletion_limiter, user.id)
