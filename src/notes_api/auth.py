"""Who is making this request? Check the access token Supabase gave them."""

import logging
import os
import uuid
from typing import Annotated, Any, Protocol

import httpx
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ValidationError
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from notes_api.db import SessionDep
from notes_api.tables import ProfileRow

logger = logging.getLogger(__name__)


# Your local Supabase. Session 5 moves these into proper settings.
SUPABASE_URL = os.environ.get("SUPABASE_URL", "http://127.0.0.1:54321")
PUBLISHABLE_KEY = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "")
ISSUER = f"{SUPABASE_URL}/auth/v1"
AUDIENCE = "authenticated"
ALGORITHMS = ["ES256"]
LEEWAY_SECONDS = 5

jwks_client = jwt.PyJWKClient(
    f"{ISSUER}/.well-known/jwks.json", lifespan=300, timeout=5
)


class User(BaseModel):
    id: uuid.UUID
    email: str
    session_id: uuid.UUID


class SigningKeys(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK: ...


def get_signing_keys() -> SigningKeys:
    return jwks_client


def decode_access_token(token: str, keys: SigningKeys) -> User:
    """Check every part of the token, or raise a PyJWT error saying what failed."""
    # if key.algorithm_name not in ALGORITHMS:
    #     raise jwt.InvalidAlgorithmError()
    claims: dict[str, Any] = jwt.decode(
        token,
        keys.get_signing_key_from_jwt(token).key,
        algorithms=ALGORITHMS,
        audience=AUDIENCE,
        issuer=ISSUER,
        leeway=LEEWAY_SECONDS,
        options={"require": ["exp", "iat", "iss", "aud", "sub", "session_id"]},
    )

    return User(
        id=claims["sub"],
        email=claims.get("email") or "",
        session_id=claims["session_id"],
    )


bearer = HTTPBearer(auto_error=False)


def unauthorized(message: str) -> HTTPException:
    return HTTPException(
        status_code=401, detail=message, headers={"WWW-Authenticate": "Bearer"}
    )


def unavailable() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail="Can't check sign-in right now",
        headers={"Retry-After": "30"},
    )


async def bearer_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> str:
    if credentials is None:
        raise unauthorized("Sign in to do this")
    return credentials.credentials


BearerToken = Annotated[str, Depends(bearer_token)]


def verified_user(
    token: BearerToken, keys: Annotated[SigningKeys, Depends(get_signing_keys)]
) -> User:
    try:
        return decode_access_token(token, keys)
    except jwt.PyJWKClientConnectionError:
        logger.warning("Couldn't download Supabase's public keys")
        raise unavailable() from None
    except (jwt.PyJWTError, ValidationError) as exc:
        logger.info("Rejected a token: %s", exc)
        raise unauthorized("Invalid or expired token") from None


VerifiedUser = Annotated[User, Depends(verified_user)]


async def current_user(user: VerifiedUser, session: SessionDep) -> User:
    """A verified user, with a profiles row made on their first request."""
    profile = await session.get(ProfileRow, user.id)
    if profile is None:
        try:
            await session.execute(
                insert(ProfileRow)
                .values(
                    id=user.id,
                    display_name=user.email.split("@")[0][:50] or "user",
                )
                .on_conflict_do_nothing(index_elements=["id"])
            )
            await session.commit()
        except IntegrityError:
            # A real token, but the account was deleted after it was issued.
            await session.rollback()
            raise unauthorized("This account no longer exists") from None

    return user


CurrentUser = Annotated[User, Depends(current_user)]


async def session_is_live(token: str) -> bool:
    """Ask Supabase Auth whether the session behind this token still exists."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"{ISSUER}/user",
            headers={"apikey": PUBLISHABLE_KEY, "Authorization": f"Bearer {token}"},
        )
    if response.status_code >= 500:
        response.raise_for_status()
    return response.status_code == 200


async def live_user(user: VerifiedUser, token: BearerToken) -> User:
    try:
        live = await session_is_live(token)
    except httpx.HTTPError:
        logger.warning("Couldn't reach Supabase Auth to check a session")
        raise unavailable() from None

    if not live:
        raise unauthorized("Your session has ended. Sign in again.")

    return user


LiveUser = Annotated[User, Depends(live_user)]
