from fastapi.testclient import TestClient

from notes_api import main

client = TestClient(main.app)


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
