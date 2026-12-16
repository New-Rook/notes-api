import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from notes_api.cursor import decode_cursor, encode_cursor
from notes_api.db import SessionDep
from notes_api.limits import rate_limit, rate_limit_by_note_creation
from notes_api.models import Note, NoteCreate, NotePage, NoteUpdate, PlainText
from notes_api.owner import OwnerId
from notes_api.tables import NoteRow, TagRow

router = APIRouter(prefix="/notes", tags=["notes"], dependencies=[Depends(rate_limit)])

MAX_NOTES_PER_USER = 1_000


async def get_note_or_404(
    note_id: uuid.UUID, session: SessionDep, owner_id: OwnerId
) -> NoteRow:
    note = await session.scalar(
        select(NoteRow)
        .where(NoteRow.id == note_id, NoteRow.owner_id == owner_id)
        .options(selectinload(NoteRow.tags))
    )
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


NoteDep = Annotated[NoteRow, Depends(get_note_or_404)]


async def find_or_create_tags(
    session: AsyncSession, owner_id: uuid.UUID, names: list[str]
) -> list[TagRow]:
    if not names:
        return []
    # Add the tags this owner doesn't have yet. ON CONFLICT DO NOTHING skips any
    # that exist, even one another request created a moment ago.
    await session.execute(
        insert(TagRow)
        .values([{"owner_id": owner_id, "name": name} for name in names])
        .on_conflict_do_nothing(index_elements=["owner_id", "name"])
    )
    # Only ever this owner's tags, so nobody can attach someone else's.
    tags = await session.scalars(
        select(TagRow).where(TagRow.owner_id == owner_id, TagRow.name.in_(names))
    )
    return list(tags)


@router.get("")
async def list_notes(
    session: SessionDep,
    owner_id: OwnerId,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    q: Annotated[str | None, Query(max_length=100), PlainText] = None,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> NotePage:
    query = (
        select(NoteRow)
        .where(NoteRow.owner_id == owner_id)
        .options(selectinload(NoteRow.tags))
        .order_by(NoteRow.created_at.desc(), NoteRow.id.desc())
        .limit(limit + 1)  # one extra row tells you whether there's another page
    )
    if q:
        query = query.where(NoteRow.title.icontains(q, autoescape=True))
    if cursor:
        try:
            created_at, note_id = decode_cursor(cursor)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid cursor") from None
        # Only the notes after the cursor, in newest-first order.
        query = query.where(
            tuple_(NoteRow.created_at, NoteRow.id) < tuple_(created_at, note_id)
        )
    rows = list(await session.scalars(query))
    page = rows[:limit]
    next_cursor: str | None = None
    if len(rows) > limit:
        next_cursor = encode_cursor(page[-1].created_at, page[-1].id)
    return NotePage(
        items=[Note.model_validate(row) for row in page], next_cursor=next_cursor
    )


@router.post("", status_code=201, dependencies=[Depends(rate_limit_by_note_creation)])
async def create_note(
    payload: NoteCreate, session: SessionDep, owner_id: OwnerId
) -> Note:
    number_of_notes = await session.scalar(
        select(func.count()).select_from(NoteRow).where(NoteRow.owner_id == owner_id)
    )
    if (number_of_notes or 0) >= MAX_NOTES_PER_USER:
        raise HTTPException(
            status_code=409,
            detail=f"Number of notes limit ({MAX_NOTES_PER_USER}) reached."
            "Delete some to create a new note.",
        )

    tags = await find_or_create_tags(session, owner_id, payload.tags)
    note = NoteRow(owner_id=owner_id, tags=tags, **payload.model_dump(exclude={"tags"}))
    session.add(note)
    # One commit for the new tags and the note: both are saved, or neither is.
    await session.commit()
    return Note.model_validate(note)


@router.get("/{note_id}")
async def read_note(note: NoteDep) -> Note:
    return Note.model_validate(note)


@router.patch("/{note_id}")
async def update_note(
    note: NoteDep, payload: NoteUpdate, session: SessionDep, owner_id: OwnerId
) -> Note:
    changes = payload.model_dump(
        exclude_unset=True, exclude_none=True, exclude={"tags"}
    )
    for field, value in changes.items():
        setattr(note, field, value)
    if payload.tags is not None:
        note.tags = await find_or_create_tags(session, owner_id, payload.tags)
    note.updated_at = datetime.now(UTC)
    await session.commit()
    return Note.model_validate(note)


@router.delete("/{note_id}", status_code=204)
async def delete_note(note: NoteDep, session: SessionDep) -> None:
    await session.delete(note)
    await session.commit()


@router.get("/{note_id}/tags")
async def read_note_tags(note: NoteDep) -> list[str]:
    return sorted(tag.name for tag in note.tags)
