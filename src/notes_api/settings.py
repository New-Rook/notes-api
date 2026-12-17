"""Every setting the API reads, checked once, in one place."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        hide_input_in_errors=True,
    )
    database_url: SecretStr = SecretStr(
        "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    )
    sql_log: bool = False
    supabase_url: str = "http://127.0.0.1:54321"
    supabase_publishable_key: str
    cors_origins: list[str] = ["http://localhost:5500"]


@lru_cache
def get_settings() -> Settings:
    """Read the settings on first use, then hand back the same object each time."""
    return Settings()  # pyright: ignore[reportCallIssue]
