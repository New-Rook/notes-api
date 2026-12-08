import base64
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "peek_token.py"


def encode(data: dict[str, object]) -> str:
    # A JWT-style part: base64url, with the trailing = signs dropped as JWTs do.
    raw = json.dumps(data).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def peek(token: str) -> subprocess.CompletedProcess[str]:
    # Run the script with the same Python that's running pytest, feed it the
    # token on standard input, and capture what it prints. check=False turns a
    # crash into a non-zero returncode instead of an exception, so the assert
    # can show you stderr.
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=token,
        capture_output=True,
        text=True,
        check=False,
    )


def test_peek_handles_parts_without_padding() -> None:
    header = encode({"alg": "ES256", "typ": "JWT"})
    payload = encode({"sub": "abc", "role": "authenticated", "exp": 1})
    # Make sure this part really has lost its padding, so the test can't pass by luck.
    assert len(payload) % 4 != 0
    result = peek(f"{header}.{payload}.signature")
    assert result.returncode == 0, result.stderr
    assert '"sub": "abc"' in result.stdout


def test_peek_rejects_something_that_is_not_a_jwt() -> None:
    result = peek("not-a-token")
    assert result.returncode != 0
    assert "Expected 3 parts" in result.stderr


def test_peek_shows_any_claims_even_with_a_fake_signature() -> None:
    header = encode({"alg": "ES256", "typ": "JWT"})
    payload = encode({"sub": "abc", "role": "service_role", "exp": 1})
    # Make sure this part really has lost its padding, so the test can't pass by luck.
    result = peek(f"{header}.{payload}.made-up")
    assert result.returncode == 0
    assert '"role": "service_role"' in result.stdout
