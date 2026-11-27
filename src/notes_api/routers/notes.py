import os
from datetime import UTC, datetime
from itertools import count
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from notes_api.models import Note, NoteCreate, NoteUpdate

router = APIRouter(prefix="/notes", tags=["notes"])

# In memory for now. Week 2 moves this into Postgres.
notes: dict[int, Note] = {}
_next_id = count(1)


def get_note_or_404(note_id: int) -> Note:
    note = notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


NoteDep = Annotated[Note, Depends(get_note_or_404)]


@router.get("")
def list_notes(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    q: str | None = None,
) -> list[Note]:
    results = list(notes.values())
    if q:
        results = [note for note in results if q.lower() in note.title.lower()]
    return results[:limit]


@router.post("", status_code=201)
def create_note(payload: NoteCreate) -> Note:
    note = Note(id=next(_next_id), created_at=datetime.now(UTC), **payload.model_dump())
    notes[note.id] = note
    return note


@router.get("/{note_id}")
def read_note(note: NoteDep) -> Note:
    return note


@router.patch("/{note_id}")
def update_note(note: NoteDep, payload: NoteUpdate) -> Note:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    updated = note.model_copy(update=changes)
    notes[note.id] = updated
    return updated


@router.delete("/{note_id}", status_code=204)
def delete_note(note: NoteDep) -> None:
    del notes[note.id]
