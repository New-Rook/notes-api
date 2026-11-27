from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from notes_api import main
from notes_api.models import Note
from notes_api.routers import notes as notes_routes

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def empty_store() -> Iterator[None]:
    notes_routes.notes.clear()
    yield
    notes_routes.notes.clear()


def test_create_note() -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Shopping"
    assert data["body"] == "Milk"


def test_read_missing_note_returns_404() -> None:
    response = client.get("/notes/999")
    assert response.status_code == 404


def test_create_note_with_empty_title_returns_422() -> None:
    response = client.post("/notes", json={"title": "", "body": "Milk"})
    assert response.status_code == 422


def test_create_note_with_id_returns_422() -> None:
    response = client.post(
        "/notes", json={"title": "Shopping", "body": "Milk", "id": 243}
    )
    assert response.status_code == 422


def test_list_notes_filters_by_q() -> None:
    for title in ["Shopping list", "Workshop ideas", "Gym plan"]:
        client.post("/notes", json={"title": title})

    response = client.get("/notes")
    assert response.status_code == 200
    assert len(response.json()) == 3

    response = client.get("/notes", params={"q": "shop"})
    assert response.status_code == 200
    titles = {note["title"] for note in response.json()}
    assert titles == {"Shopping list", "Workshop ideas"}

    response = client.get("/notes", params={"q": "nonotes"})
    assert response.status_code == 200
    assert len(response.json()) == 0


def test_read_note_returns_its_title() -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    note_id = response.json()["id"]
    response = client.get(f"/notes/{note_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Shopping"

    response = client.get(f"/notes/{note_id + 1}")
    assert response.status_code == 404

    response = client.get("/notes/abc")
    assert response.status_code == 422


def test_patch_title_keeps_body() -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    note_id = response.json()["id"]
    response = client.patch(f"/notes/{note_id}", json={"title": "Big list"})
    note = response.json()
    assert note["title"] == "Big list"
    assert note["body"] == "Milk"
    assert response.status_code == 200

    response = client.patch(f"/notes/{note_id}", json={"title": None})
    note = response.json()
    assert note["title"] == "Big list"
    assert note["body"] == "Milk"
    assert response.status_code == 200


def test_deleted_note_returns_404() -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    note_id = response.json()["id"]

    response = client.delete(f"/notes/{note_id}")
    assert response.status_code == 204

    response = client.get(f"/notes/{note_id}")
    assert response.status_code == 404


def test_missing_note_uses_error_shape() -> None:
    response = client.get("/notes/999")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Note not found"}
    }


def test_unexpected_error_returns_safe_500() -> None:
    def broken() -> Note:
        raise RuntimeError("database password is hunter2")

    main.app.dependency_overrides[notes_routes.get_note_or_404] = broken
    try:
        response = TestClient(main.app, raise_server_exceptions=False).get("/notes/1")
    finally:
        main.app.dependency_overrides.clear()
    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "internal_error", "message": "Something went wrong"}
    }
    assert "hunter2" not in response.text


def test_unknown_url_returns_404_with_error_shape() -> None:
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_unknown_url_returns_405_with_error_shape() -> None:
    response = client.put("/notes")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


def test_note_with_empty_title_returns_422() -> None:
    response = client.post("/notes", json={"title": "", "body": "Milk"})
    assert response.status_code == 422
    assert "body.title" in [
        field["field"] for field in response.json()["error"]["fields"]
    ]


def test_validation_error_returns_safe_422() -> None:
    response = client.post(
        "/notes",
        json={
            "title": "SECRET" + "x" * 294,
            "body": "Milk",
        },
    )
    assert response.status_code == 422
    assert "SECRET" not in response.text


def test_cors_options_for_allowed_origins_returns_allowed_origins() -> None:
    response = client.options(
        "/notes",
        headers={
            "Origin": "http://localhost:5500",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"


def test_cors_options_for_not_allowed_origins_returns_400() -> None:
    response = client.options(
        "/notes",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 400
