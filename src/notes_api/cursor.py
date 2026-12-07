import base64
import uuid
from datetime import datetime


def encode_cursor(created_at: datetime, note_id: uuid.UUID) -> str:
    text = f"{created_at.isoformat()}|{note_id}"
    return base64.urlsafe_b64encode(text.encode()).decode()


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    """Turn a cursor back into its parts. Raises ValueError if it isn't one of ours."""
    text = base64.urlsafe_b64decode(cursor).decode()
    created_text, id_text = text.split("|")
    created_at = datetime.fromisoformat(created_text)
    if created_at.tzinfo is None:
        raise ValueError("The cursor's time has no time zone")
    return created_at, uuid.UUID(id_text)
