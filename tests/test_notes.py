from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from notes_api import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def empty_store() -> Iterator[None]:
    main.notes.clear()
    yield
    main.notes.clear()


def test_create_note() -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Shopping"
    assert data["body"] == "Milk"


def test_read_missing_note_returns_404() -> None:
    response = client.get("/notes/999")
    assert response.status_code == 404


def test_create_note_with_empty_title_returns_404() -> None:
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
