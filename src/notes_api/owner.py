import uuid
from typing import Annotated

from fastapi import Depends
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from notes_api.auth import User, VerifiedUser, unauthorized
from notes_api.db import SessionDep
from notes_api.tables import ProfileRow


async def current_user(user: VerifiedUser, session: SessionDep) -> User:
    """A verified user, with a profiles row made on their first request."""
    if await session.get(ProfileRow, user.id) is None:
        name = (user.email.split("@")[0] or "user")[:50]
        try:
            await session.execute(
                insert(ProfileRow)
                .values(id=user.id, display_name=name)
                .on_conflict_do_nothing(index_elements=["id"])
            )
            await session.commit()
        except IntegrityError:
            # A real token, but the account was deleted after it was issued.
            await session.rollback()
            raise unauthorized("This account no longer exists") from None
    return user


CurrentUser = Annotated[User, Depends(current_user)]


async def get_owner_id(user: CurrentUser) -> uuid.UUID:
    return user.id


OwnerId = Annotated[uuid.UUID, Depends(get_owner_id)]
