import pytest

from notes_api import limits


@pytest.fixture(autouse=True)
def fresh_rate_limits() -> None:
    limits.limiter.reset()
    limits.note_creation_limiter.reset()
    limits.account_deletion_limiter.reset()
