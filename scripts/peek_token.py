"""Show what's inside a JWT, without checking it.

Usage: echo "$TOKEN" | uv run python scripts/peek_token.py

This only decodes. It never checks the signature, so anyone could have
written what it prints. Session 2 verifies tokens properly.
"""

import base64
import json
import sys
from datetime import UTC, datetime
from typing import Any


def decode_part(part: str) -> dict[str, Any]:
    # json.loads returns Any, so the annotation tells strict mypy what to expect.
    missing_equal_signs = -len(part) % 4
    padded_part = part + ("=" * missing_equal_signs)
    data: dict[str, Any] = json.loads(base64.urlsafe_b64decode(padded_part))
    return data


def main() -> None:
    # Read the token from standard input, not from an argument. Arguments end up
    # in your shell history and in the list of running programs; piped input doesn't.
    token = sys.stdin.read().strip()
    parts = token.split(".")
    if len(parts) != 3:
        # SystemExit prints the message to stderr and exits with code 1, so
        # scripts and tests can tell it failed.
        raise SystemExit(f"Expected 3 parts separated by dots, got {len(parts)}.")
    header, payload = decode_part(parts[0]), decode_part(parts[1])
    print("Header:", json.dumps(header, indent=2))
    print("Payload:", json.dumps(payload, indent=2))
    for name in ("iat", "exp"):
        if isinstance(payload.get(name), int):
            # Turn Unix seconds into a readable time.
            when = datetime.fromtimestamp(payload[name], tz=UTC)
            print(f"{name}: {when:%Y-%m-%d %H:%M:%S} UTC")
    print(f"Signature: {len(parts[2])} characters, NOT checked")


if __name__ == "__main__":
    main()
