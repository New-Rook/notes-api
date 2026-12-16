import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from notes_api.auth import CurrentUser, LiveUser, unauthorized
from notes_api.db import SessionDep
from notes_api.limits import rate_limit_by_token
from notes_api.tables import ProfileRow

router = APIRouter(
    prefix="/me", tags=["me"], dependencies=[Depends(rate_limit_by_token)]
)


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


class SessionStatus(BaseModel):
    session_id: uuid.UUID
    status: str = "active"


@router.get("/session")
async def check_session(user: LiveUser) -> SessionStatus:
    return SessionStatus(session_id=user.session_id)
