import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from notes_api.admin import AccountDeleterDep, AdminUnavailable
from notes_api.auth import LiveUser, unauthorized
from notes_api.db import SessionDep
from notes_api.limits import limit_account_deletion, rate_limit_by_token
from notes_api.owner import CurrentUser
from notes_api.tables import ProfileRow

logger = logging.getLogger(__name__)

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


@router.delete("", status_code=204, dependencies=[Depends(limit_account_deletion)])
def delete_me(user: LiveUser, delete_account: AccountDeleterDep) -> None:
    """Delete the signed-in user's account, and everything in it."""
    try:
        delete_account(user.id)
    except AdminUnavailable as exc:
        logger.warning("Couldn't delete an account: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Can't delete your account right now. Try again later.",
        ) from None
