import pytest
from pydantic import SecretStr, ValidationError

from notes_api.settings import Settings


@pytest.mark.parametrize("origin", ["http://localhost:5500/", "localhost:5500"])
def test_a_bad_origin_stops_startup(origin: str) -> None:
    with pytest.raises(ValidationError, match="cors_origins"):
        Settings(
            supabase_publishable_key="test",
            supabase_secret_key=SecretStr("test"),
            cors_origins=[origin],
        )
