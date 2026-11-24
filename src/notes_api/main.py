from datetime import UTC, datetime
from itertools import count
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

from notes_api.models import Note, NoteCreate, NoteUpdate

app = FastAPI(title="Notes API")

# In memory for now. Week 2 moves this into Postgres.
notes: dict[int, Note] = {}
_next_id = count(1)


@app.get("/notes")
def list_notes(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    q: str | None = None,
) -> list[Note]:
    results = list(notes.values())
    if q:
        print(notes)
        print(results)
        results = [note for note in results if q.lower() in note.title.lower()]
    return results[:limit]


@app.post("/notes", status_code=201)
def create_note(payload: NoteCreate) -> Note:
    note = Note(id=next(_next_id), created_at=datetime.now(UTC), **payload.model_dump())
    notes[note.id] = note
    return note


def get_note_or_404(note_id: int) -> Note:
    note = notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@app.get("/notes/{note_id}")
def read_note(note_id: int) -> Note:
    return get_note_or_404(note_id)


@app.patch("/notes/{note_id}")
def update_note(note_id: int, payload: NoteUpdate) -> Note:
    note = get_note_or_404(note_id)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    updated = note.model_copy(update=changes)
    notes[note_id] = updated
    return updated


@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int) -> None:
    get_note_or_404(note_id)
    del notes[note_id]
