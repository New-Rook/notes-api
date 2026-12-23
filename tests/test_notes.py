import uuid
from collections.abc import AsyncIterator, Iterator

import pytest
from fastapi.routing import APIRoute, iter_route_contexts
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from notes_api import db, main, owner
from notes_api.models import NoteCreate
from notes_api.routers import notes as notes_routes
from notes_api.tables import NoteRow

client = TestClient(main.app)

# TestClient runs each request on a new event loop, and a pooled connection
# can't move between loops. NullPool opens a fresh connection every time.
test_engine = create_async_engine(db.DATABASE_URL, poolclass=NullPool)
TestSession = async_sessionmaker(test_engine, expire_on_commit=False)
setup_engine = create_engine(db.ADMIN_DATABASE_URL, poolclass=NullPool)


async def get_test_session(owner_id: owner.OwnerId) -> AsyncIterator[AsyncSession]:
    async with TestSession() as session:
        db.run_as(session, owner_id)
        yield session


@pytest.fixture(autouse=True)
def test_dependencies() -> Iterator[None]:
    main.app.dependency_overrides[db.get_session] = get_test_session
    main.app.dependency_overrides[owner.get_owner_id] = uuid.uuid4
    yield
    main.app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def tester_id() -> uuid.UUID:
    with setup_engine.begin() as conn:
        found = conn.scalar(
            text("select id from auth.users where email = 'tester@example.com'")
        )
        if found is None:
            pytest.fail("Create tester@example.com in Studio first")
        conn.execute(
            text(
                "insert into profiles (id, display_name) values (:id, 'tester') "
                "on conflict (id) do nothing"
            ),
            {"id": found},
        )
    return uuid.UUID(str(found))


def delete_data_of(user_id: uuid.UUID) -> None:
    with setup_engine.begin() as conn:
        conn.execute(text("delete from notes where owner_id = :id"), {"id": user_id})
        conn.execute(text("delete from tags where owner_id = :id"), {"id": user_id})


def add_notes_in_one_transaction(owner_id: uuid.UUID, count: int) -> None:
    # One transaction means one now(), so every note gets the same created_at.
    with setup_engine.begin() as conn:
        conn.execute(
            text("insert into notes (owner_id, title) values (:id, :title)"),
            [{"id": owner_id, "title": f"Note {n}"} for n in range(1, count + 1)],
        )


@pytest.fixture
def as_tester(tester_id: uuid.UUID) -> Iterator[uuid.UUID]:
    delete_data_of(tester_id)
    main.app.dependency_overrides[owner.get_owner_id] = lambda: tester_id
    yield tester_id
    delete_data_of(tester_id)


def act_as(user_id: uuid.UUID) -> None:
    """Make the API treat every request as coming from this user."""
    main.app.dependency_overrides[owner.get_owner_id] = lambda: user_id


@pytest.mark.db
def test_create_note(as_tester: uuid.UUID) -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Shopping"
    assert data["body"] == "Milk"


@pytest.mark.db
def test_read_missing_note_returns_404() -> None:
    response = client.get(f"/notes/{uuid.uuid4()}")
    assert response.status_code == 404


def test_create_note_with_empty_title_returns_422() -> None:
    response = client.post("/notes", json={"title": "", "body": "Milk"})
    assert response.status_code == 422


def test_create_note_with_id_returns_422() -> None:
    response = client.post(
        "/notes", json={"title": "Shopping", "body": "Milk", "id": 243}
    )
    assert response.status_code == 422


@pytest.mark.db
def test_list_returns_notes_and_q_filters_them(as_tester: uuid.UUID) -> None:
    for title in ["Shopping list", "Workshop ideas", "Gym plan"]:
        client.post("/notes", json={"title": title})

    response = client.get("/notes")
    assert response.status_code == 200
    assert len(response.json()["items"]) == 3

    response = client.get("/notes", params={"q": "shop"})
    assert response.status_code == 200
    titles = {note["title"] for note in response.json()["items"]}
    assert titles == {"Shopping list", "Workshop ideas"}

    response = client.get("/notes", params={"q": "nonotes"})
    assert response.status_code == 200
    assert len(response.json()["items"]) == 0


@pytest.mark.db
def test_read_note_returns_it(as_tester: uuid.UUID) -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    note_id = response.json()["id"]
    response = client.get(f"/notes/{note_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Shopping"

    response = client.get(f"/notes/{uuid.uuid4()}")
    assert response.status_code == 404

    response = client.get("/notes/abc")
    assert response.status_code == 422


@pytest.mark.db
def test_patch_with_only_a_title_keeps_the_body(as_tester: uuid.UUID) -> None:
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


@pytest.mark.db
def test_deleted_note_is_gone(as_tester: uuid.UUID) -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    note_id = response.json()["id"]

    response = client.delete(f"/notes/{note_id}")
    assert response.status_code == 204

    response = client.get(f"/notes/{note_id}")
    assert response.status_code == 404


@pytest.mark.db
def test_missing_note_uses_error_shape() -> None:
    response = client.get(f"/notes/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Note not found"}
    }


def test_unexpected_error_returns_safe_500() -> None:
    def broken() -> NoteRow:
        raise RuntimeError("database password is hunter2")

    main.app.dependency_overrides[notes_routes.get_note_or_404] = broken

    response = TestClient(main.app, raise_server_exceptions=False).get("/notes/1")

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


def test_id_that_is_not_a_uuid_returns_422() -> None:
    response = client.get("/notes/999")
    assert response.status_code == 422


@pytest.mark.db
def test_patch_cannot_change_owner(as_tester: uuid.UUID) -> None:
    response = client.post("/notes", json={"title": "Shopping", "body": "Milk"})
    note_id = response.json()["id"]
    response = client.patch(
        f"/notes/{note_id}",
        json={"title": "My Shopping", "body": "Milk", "owner_id": str(uuid.uuid4())},
    )
    assert response.status_code == 422


@pytest.mark.db
def test_other_peoples_notes_are_not_found(as_tester: uuid.UUID) -> None:
    created = client.post("/notes", json={"title": "Private"}).json()
    main.app.dependency_overrides[owner.get_owner_id] = uuid.uuid4
    assert client.get(f"/notes/{created['id']}").status_code == 404


def test_bad_cursor_returns_400() -> None:
    response = client.get("/notes", params={"cursor": "not-a-cursor"})
    assert response.status_code == 400
    assert response.json() == {
        "error": {"code": "bad_request", "message": "Invalid cursor"}
    }


def test_too_many_tags_returns_422() -> None:
    tags = [f"tag{n}" for n in range(11)]
    response = client.post("/notes", json={"title": "Busy", "tags": tags})
    assert response.status_code == 422


@pytest.mark.db
def test_note_saves_its_tags(as_tester: uuid.UUID) -> None:
    created = client.post(
        "/notes", json={"title": "Tagged", "tags": ["Work", " home "]}
    ).json()
    assert created["tags"] == ["home", "work"]
    assert client.get(f"/notes/{created['id']}").json()["tags"] == ["home", "work"]


@pytest.mark.db
def test_pages_cover_every_note_once(as_tester: uuid.UUID) -> None:
    add_notes_in_one_transaction(as_tester, 5)
    titles: list[str] = []
    params: dict[str, str | int] = {"limit": 2}
    for _ in range(10):  # a safety net, so a bug can't loop for ever
        page = client.get("/notes", params=params).json()
        titles += [note["title"] for note in page["items"]]
        if page["next_cursor"] is None:
            break
        params["cursor"] = page["next_cursor"]
    assert sorted(titles) == ["Note 1", "Note 2", "Note 3", "Note 4", "Note 5"]


@pytest.mark.db
def test_patch_replaces_tags(as_tester: uuid.UUID) -> None:
    created = client.post("/notes", json={"title": "Plans", "tags": ["work"]}).json()
    response = client.patch(f"/notes/{created['id']}", json={"tags": ["home"]})
    assert response.json()["tags"] == ["home"]


@pytest.mark.db
@pytest.mark.parametrize(
    ("method", "body"),
    [("GET", None), ("PATCH", {"title": "Changed by an intruder"}), ("DELETE", None)],
)
def test_intruders_get_404_and_change_nothing(
    as_tester: uuid.UUID, method: str, body: dict[str, str] | None
) -> None:
    note = client.post("/notes", json={"title": "Private"}).json()
    act_as(uuid.uuid4())
    response = client.request(method, f"/notes/{note['id']}", json=body)
    assert response.status_code == 404
    act_as(as_tester)
    after = client.get(f"/notes/{note['id']}")
    assert after.status_code == 200
    assert after.json()["title"] == "Private"


@pytest.mark.db
def test_someone_elses_note_looks_like_a_missing_one(as_tester: uuid.UUID):
    note = client.post("/notes", json={"title": "Private"}).json()
    act_as(uuid.uuid4())
    response_for_real_note = client.get(f"/notes/{note['id']}")
    response_for_non_existent_note = client.get(f"/notes/{uuid.uuid4()}")
    assert (
        response_for_real_note.status_code
        == response_for_non_existent_note.status_code
        == 404
    )
    assert response_for_real_note.json() == response_for_non_existent_note.json()


@pytest.mark.db
def test_intruders_list_search_and_cursor_find_nothing(as_tester: uuid.UUID) -> None:
    add_notes_in_one_transaction(as_tester, 3)
    response = client.get("/notes", params={"limit": 2})
    next_cursor = response.json()["next_cursor"]
    assert next_cursor is not None
    act_as(uuid.uuid4())
    for params in [{}, {"q": "Note"}, {"cursor": next_cursor}]:
        response = client.get("/notes", params=params)
        assert response.status_code == 200, params
        assert response.json()["items"] == [], params


@pytest.mark.db
def test_every_note_route_hides_other_peoples_notes(as_tester: uuid.UUID) -> None:
    note = client.post("/notes", json={"title": "Private"}).json()

    act_as(uuid.uuid4())

    for context in iter_route_contexts(main.app.routes):
        if not isinstance(context.original_route, APIRoute):
            continue

        assert context.methods is not None
        assert context.path is not None

        if "{note_id}" not in context.path:
            continue

        path = context.path.replace("{note_id}", note["id"])
        for method in sorted(context.methods):
            body = {"title": "Changed by an intruder"} if method == "PATCH" else None
            response = client.request(method, path, json=body)
            assert response.status_code == 404, f"{method} {context.path} let them in"

    act_as(as_tester)
    assert client.get(f"/notes/{note['id']}").json()["title"] == "Private"


@pytest.mark.parametrize(
    "body",
    [
        {"title": "   "},
        {"title": "a\u0000b"},
        {"title": "Fine", "body": "bell\u0007"},
        {"title": "Fine", "tags": ["ok", "bad\u001btag"]},
        {"title": "Shop\N{ZERO WIDTH SPACE}ping"},
    ],
)
def test_strange_text_gets_422(body: dict[str, object]) -> None:
    response = client.post("/notes", json=body)
    assert response.status_code == 422


def test_titles_are_trimmed_and_bodies_keep_their_lines() -> None:
    note = NoteCreate(title="  Shopping  ", body="eggs\n\tmilk\r\n")
    assert note.title == "Shopping"
    assert note.body == "eggs\n\tmilk\r\n"


@pytest.mark.parametrize("q", ["a" * 101, "bad\u0000search"])
def test_bad_search_gets_422(q: str) -> None:
    response = client.get("/notes", params={"q": q})
    assert response.status_code == 422
    assert response.json()["error"]["fields"][0]["field"] == "query.q"


@pytest.mark.db
def test_note_cap_returns_409(
    as_tester: uuid.UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(notes_routes, "MAX_NOTES_PER_USER", 3)
    add_notes_in_one_transaction(as_tester, 3)
    response = client.post("/notes", json={"title": "4th Note"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
    assert len(client.get("/notes").json()["items"]) == 3
