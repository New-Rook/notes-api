"""Every setting the API reads, checked once, in one place."""

from functools import lru_cache
from typing import Annotated

from pydantic import AfterValidator, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def check_origin(origin: str) -> str:
    """An origin is a scheme and a host, with no slash at the end."""
    if not origin.startswith(("http://", "https://")) or origin.endswith("/"):
        raise ValueError("an origin looks like https://app.example.com")
    return origin


Origin = Annotated[str, AfterValidator(check_origin)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
    )
    database_url: SecretStr
    # Only for Alembic and for tests that check the database itself.
    admin_database_url: SecretStr = SecretStr(
        "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    )
    sql_log: bool = False
    supabase_url: str = "http://127.0.0.1:54321"
    supabase_publishable_key: str
    supabase_secret_key: SecretStr
    cors_origins: list[Origin] = ["http://localhost:5500"]


@lru_cache
def get_settings() -> Settings:
    """Read the settings on first use, then hand back the same object each time."""
    return Settings()  # pyright: ignore[reportCallIssue]
