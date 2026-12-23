"""Fill your local database with test notes for DEV_OWNER_ID.

Run it with: uv run --env-file .env python scripts/seed.py
It deletes that user's notes and tags first, so every run gives the same data.
"""

import asyncio
import os
import uuid

from sqlalchemy import delete
from sqlalchemy.engine import make_url

from notes_api.db import DATABASE_URL, SessionFactory, engine, run_as
from notes_api.tables import NoteRow, TagRow

NOTE_COUNT = 45
TAG_NAMES = ["home", "ideas", "reading", "shopping", "work"]


async def seed() -> None:
    host = make_url(DATABASE_URL).host
    if host not in {"127.0.0.1", "localhost"}:
        raise SystemExit(f"Refusing to seed {host}: this is for your local database.")
    owner_id = uuid.UUID(os.environ["DEV_OWNER_ID"])

    async with SessionFactory() as session:
        run_as(session, owner_id)
        await session.execute(delete(NoteRow).where(NoteRow.owner_id == owner_id))
        await session.execute(delete(TagRow).where(TagRow.owner_id == owner_id))
        tags = [TagRow(owner_id=owner_id, name=name) for name in TAG_NAMES]
        for number in range(1, NOTE_COUNT + 1):
            first = number % len(tags)
            session.add(
                NoteRow(
                    owner_id=owner_id,
                    title=f"Seed note {number}",
                    body=f"Test note number {number}.",
                    tags=tags[first : first + 2],
                )
            )
        await session.commit()
    await engine.dispose()
    print(f"Added {NOTE_COUNT} notes and {len(TAG_NAMES)} tags.")


if __name__ == "__main__":
    asyncio.run(seed())
