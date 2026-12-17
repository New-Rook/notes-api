import base64
import json
import re
import time
import uuid
from collections.abc import Iterator

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.routing import APIRoute, iter_route_contexts
from fastapi.testclient import TestClient
from jwt.algorithms import ECAlgorithm

from notes_api import admin, auth, main

client = TestClient(main.app)
# Routes anyone may call without signing in, as (method, path). Keep it short.
PUBLIC_ROUTES: set[tuple[str, str]] = set()

TEST_KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_KEY = ec.generate_private_key(ec.SECP256R1())


class FakeKeys:
    """Stands in for PyJWKClient, and always hands back the trusted test key."""

    def __init__(self) -> None:
        public = ECAlgorithm.to_jwk(TEST_KEY.public_key(), as_dict=True)
        self.key = jwt.PyJWK({**public, "kid": "test-key", "alg": "ES256"})

    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK:
        return self.key


FAKE_KEYS = FakeKeys()


@pytest.fixture(autouse=True)
def trust_the_test_key() -> Iterator[None]:
    main.app.dependency_overrides[auth.get_signing_keys] = lambda: FAKE_KEYS
    yield
    main.app.dependency_overrides.clear()


def good_claims(**changes: object) -> dict[str, object]:
    now = int(time.time())
    claims: dict[str, object] = {
        "iss": auth.ISSUER,
        "aud": auth.AUDIENCE,
        "sub": str(uuid.uuid4()),
        "session_id": str(uuid.uuid4()),
        "email": "someone@example.com",
        "role": "authenticated",
        "iat": now,
        "exp": now + 3600,
    }
    return claims | changes


def make_token(key: ec.EllipticCurvePrivateKey = TEST_KEY, **changes: object) -> str:
    claims = good_claims(**changes)
    return jwt.encode(claims, key, algorithm="ES256", headers={"kid": "test-key"})


def rejection(token: str) -> str:
    """Send the token to /me, check it's refused, and return the reason given."""
    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    message: str = response.json()["error"]["message"]
    return message


def test_no_token_gets_401() -> None:
    response = client.get("/me")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_notes_need_a_token_too() -> None:
    assert client.get("/notes").status_code == 401


def test_a_good_token_decodes() -> None:
    user_id = uuid.uuid4()
    user = auth.decode_access_token(make_token(sub=str(user_id)), FAKE_KEYS)
    assert user.id == user_id


def test_expired_token_gets_401() -> None:
    an_hour_ago = int(time.time()) - 3600
    token = make_token(iat=an_hour_ago - 3600, exp=an_hour_ago)
    assert rejection(token) == "Invalid or expired token"


def test_wrong_audience() -> None:
    token = make_token(aud="some other audience")
    assert rejection(token) == "Invalid or expired token"


def test_wrong_issuer() -> None:
    token = make_token(iss="some other issuer")
    assert rejection(token) == "Invalid or expired token"


def test_signed_with_forged_key() -> None:
    token = make_token(key=OTHER_KEY)
    assert rejection(token) == "Invalid or expired token"


def test_edited_payload() -> None:
    original_token = make_token()
    header_encoded, payload_encoded, signature_encoded = original_token.split(".")
    payload = json.loads(
        base64.urlsafe_b64decode(payload_encoded + "=" * (-len(payload_encoded) % 4))
    )
    payload["sub"] = "edited sub"
    token = token = (
        f"{header_encoded}.{base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')}.{signature_encoded}"
    )
    assert rejection(token) == "Invalid or expired token"


def test_alg_set_to_none() -> None:
    token = jwt.encode(good_claims(), "", algorithm="none", headers={"kid": "test-key"})
    assert rejection(token) == "Invalid or expired token"


def use_session_check(
    monkeypatch: pytest.MonkeyPatch, answer: bool | Exception
) -> None:
    async def fake_session_is_live(token: str) -> bool:
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(auth, "session_is_live", fake_session_is_live)


def check_session(token: str) -> int:
    response = client.get("/me/session", headers={"Authorization": f"Bearer {token}"})
    return response.status_code


def test_live_session_returns_200(monkeypatch: pytest.MonkeyPatch) -> None:
    use_session_check(monkeypatch, True)
    assert check_session(make_token()) == 200


def test_ended_session_gets_401(monkeypatch: pytest.MonkeyPatch) -> None:
    use_session_check(monkeypatch, False)
    assert check_session(make_token()) == 401


def test_supabase_unreachable_gets_503(monkeypatch: pytest.MonkeyPatch) -> None:
    use_session_check(monkeypatch, httpx.ConnectError("Supabase is down"))
    assert check_session(make_token()) == 503


def test_supabase_unreachable_says_when_to_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_session_check(monkeypatch, httpx.ConnectError("Supabase is down"))
    response = client.get(
        "/me/session", headers={"Authorization": f"Bearer {make_token()}"}
    )
    assert response.headers["Retry-After"] == "30"


def test_every_route_needs_a_token() -> None:
    for context in iter_route_contexts(main.app.routes):
        if not isinstance(context.original_route, APIRoute):
            continue  # /docs and /openapi.json come from FastAPI itself
        assert context.methods is not None
        template = context.path
        path = re.sub(r"\{[^}]*\}", str(uuid.uuid4()), template or "")
        for method in sorted(context.methods):
            if (method, template) in PUBLIC_ROUTES:
                continue
            response = client.request(method, path)
            assert response.status_code == 401, f"{method} {template} needs no token"


def use_deleter(fail: bool = False) -> list[uuid.UUID]:
    """Swap Supabase's admin API for a fake. Returns the ids it was asked to delete."""
    deleted: list[uuid.UUID] = []

    def fake_delete(user_id: uuid.UUID) -> None:
        if fail:
            raise admin.AdminUnavailable("Supabase is down")
        deleted.append(user_id)

    main.app.dependency_overrides[admin.get_account_deleter] = lambda: fake_delete
    return deleted


def call_delete_me(token: str) -> int:
    response = client.delete("/me", headers={"Authorization": f"Bearer {token}"})
    return response.status_code


def test_delete_me_deletes_your_account(monkeypatch: pytest.MonkeyPatch) -> None:
    use_session_check(monkeypatch, True)
    deleted = use_deleter()
    user_id = uuid.uuid4()
    assert call_delete_me(make_token(sub=str(user_id))) == 204
    assert deleted == [user_id]


def test_ended_session_deletes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    use_session_check(monkeypatch, False)
    deleted = use_deleter()
    assert call_delete_me(make_token()) == 401
    assert deleted == []


def test_supabase_down_gets_503(monkeypatch: pytest.MonkeyPatch) -> None:
    use_session_check(monkeypatch, True)
    use_deleter(fail=True)
    assert call_delete_me(make_token()) == 503


def test_account_deletion_limit_gets_429(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_session_check(monkeypatch, True)
    use_deleter(fail=True)
    token = make_token()
    assert [call_delete_me(token) for _ in range(4)] == [503, 503, 503, 429]
