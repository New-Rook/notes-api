import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from notes_api import limits, main, owner
from notes_api.limits import RateLimiter

client = TestClient(main.app)


class FakeClock:
    """A clock that only moves when the test moves it."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture(autouse=True)
def clear_overrides() -> Iterator[None]:
    yield
    main.app.dependency_overrides.clear()


def test_huge_body_gets_413() -> None:
    body = b"x" * (main.MAX_BODY_BYTES + 1)
    response = client.post(
        "/notes", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413
    assert response.text == "Content Too Large"


def test_huge_chunked_body_gets_413_in_your_error_shape() -> None:
    chunks = iter([b"x" * main.MAX_BODY_BYTES, b"x"])
    response = client.post(
        "/notes", content=chunks, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413
    assert response.json() == {
        "error": {"code": "content_too_large", "message": "Content Too Large"}
    }


def test_limiter_allows_the_limit_then_says_how_long_to_wait() -> None:
    clock = FakeClock()
    limiter = RateLimiter(limit=3, window=60, clock=clock)
    alice = uuid.uuid4()
    assert [limiter.check(alice) for _ in range(3)] == [None, None, None]
    clock.now += 20
    assert limiter.check(alice) == 40
    clock.now += 40
    assert limiter.check(alice) is None


def test_limiter_counts_each_user_separately() -> None:
    limiter = RateLimiter(limit=1, window=60, clock=FakeClock())
    alice, bob = uuid.uuid4(), uuid.uuid4()
    assert limiter.check(alice) is None
    assert limiter.check(alice) is not None
    assert limiter.check(bob) is None


def test_too_many_requests_get_429() -> None:
    user_id = uuid.uuid4()
    main.app.dependency_overrides[owner.get_owner_id] = lambda: user_id
    for _ in range(limits.limiter.limit):
        limits.limiter.check(user_id)
    response = client.get("/notes")
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    assert response.json()["error"]["code"] == "rate_limited"


def test_too_many_note_creations_get_429() -> None:
    user_id = uuid.uuid4()
    main.app.dependency_overrides[owner.get_owner_id] = lambda: user_id
    for _ in range(limits.note_creation_limiter.limit):
        limits.note_creation_limiter.check(user_id)
    response = client.post("/notes", json={"title": "The n+1 note"})
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    assert response.json()["error"]["code"] == "rate_limited"
