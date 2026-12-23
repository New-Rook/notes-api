import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Connection, event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, SessionTransaction

from notes_api.auth import VerifiedUser
from notes_api.settings import get_settings

settings = get_settings()
DATABASE_URL = settings.database_url.get_secret_value()
ADMIN_DATABASE_URL = settings.admin_database_url.get_secret_value()

# SQL_LOG=1 prints every statement the app sends. It's for your own machine only,
# because the log also shows the values, which can include people's data.
if settings.sql_log:
    logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)

engine = create_async_engine(DATABASE_URL)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)


def run_as(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Run every transaction in this session as the user, so their policies apply."""
    claims = json.dumps({"sub": str(user_id), "role": "authenticated"})

    def start_as_user(
        _session: Session, _transaction: SessionTransaction, connection: Connection
    ) -> None:
        connection.execute(
            text("select set_config('request.jwt.claims', :claims, true)"),
            {"claims": claims},
        )
        connection.execute(text("set local role authenticated"))

    event.listen(session.sync_session, "after_begin", start_as_user)


async def get_session(user: VerifiedUser) -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        run_as(session, user.id)
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
