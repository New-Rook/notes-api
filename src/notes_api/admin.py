"""Supabase's admin API. The only code that ever touches the secret key."""

import uuid
from collections.abc import Callable
from functools import cache
from typing import Annotated

from fastapi import Depends

from notes_api.settings import get_settings
from supabase import AuthError, Client, ClientOptions, create_client


class AdminUnavailable(Exception):
    """Supabase's admin API couldn't do what was asked."""


@cache
def supabase_admin() -> Client:
    """One Supabase client holding the secret key, made the first time it's needed."""
    settings = get_settings()
    return create_client(
        settings.supabase_url,
        settings.supabase_secret_key.get_secret_value(),
        options=ClientOptions(auto_refresh_token=False, persist_session=False),
    )


def delete_with_supabase(user_id: uuid.UUID) -> None:
    """Delete a user from Supabase Auth. Postgres cascades to the rest."""
    try:
        supabase_admin().auth.admin.delete_user(str(user_id))
    except AuthError as exc:
        raise AdminUnavailable(str(exc)) from exc


AccountDeleter = Callable[[uuid.UUID], None]


def get_account_deleter() -> AccountDeleter:
    return delete_with_supabase


AccountDeleterDep = Annotated[AccountDeleter, Depends(get_account_deleter)]
