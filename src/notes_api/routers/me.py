import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from notes_api.auth import CurrentUser, unauthorized
from notes_api.db import SessionDep
from notes_api.tables import ProfileRow

router = APIRouter(prefix="/me", tags=["me"])


class Me(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str


@router.get("")
async def read_me(user: CurrentUser, session: SessionDep) -> Me:
    profile = await session.get(ProfileRow, user.id)
    if profile is None:
        raise unauthorized("This account no longer exists")
    return Me(id=user.id, email=user.email, display_name=profile.display_name)
