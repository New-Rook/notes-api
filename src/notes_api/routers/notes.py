import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select

from notes_api.db import SessionDep
from notes_api.models import Note, NoteCreate, NoteUpdate
from notes_api.owner import OwnerId
from notes_api.tables import NoteRow

router = APIRouter(prefix="/notes", tags=["notes"])


async def get_note_or_404(
    note_id: uuid.UUID, session: SessionDep, owner_id: OwnerId
) -> NoteRow:
    note = await session.scalar(
        select(NoteRow).where(NoteRow.id == note_id, NoteRow.owner_id == owner_id)
    )
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


NoteDep = Annotated[NoteRow, Depends(get_note_or_404)]


@router.get("")
async def list_notes(
    session: SessionDep,
    owner_id: OwnerId,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    q: str | None = None,
) -> list[Note]:
    query = select(NoteRow).where(NoteRow.owner_id == owner_id)
    if q:
        query = query.where(NoteRow.title.icontains(q, autoescape=True))
    query = query.order_by(NoteRow.created_at.desc(), NoteRow.id.desc()).limit(limit)
    rows = await session.scalars(query)
    return [Note.model_validate(row) for row in rows]


@router.post("", status_code=201)
async def create_note(
    payload: NoteCreate, session: SessionDep, owner_id: OwnerId
) -> Note:
    note = NoteRow(owner_id=owner_id, **payload.model_dump())
    session.add(note)
    await session.commit()
    return Note.model_validate(note)


@router.get("/{note_id}")
async def read_note(note: NoteDep) -> Note:
    return Note.model_validate(note)


@router.patch("/{note_id}")
async def update_note(note: NoteDep, payload: NoteUpdate, session: SessionDep) -> Note:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in changes.items():
        setattr(note, field, value)
    note.updated_at = datetime.now(UTC)
    await session.commit()
    return Note.model_validate(note)


@router.delete("/{note_id}", status_code=204)
async def delete_note(note: NoteDep, session: SessionDep) -> None:
    await session.delete(note)
    await session.commit()
