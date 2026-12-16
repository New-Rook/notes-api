import re
import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

# Invisible control characters. Tab, newline and carriage return are allowed.
# zero-width joiner is also allowed to allow certain emojis.
CONTROL_CHARACTERS = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f"
    r"\N{ZERO WIDTH SPACE}\N{ZERO WIDTH NO-BREAK SPACE}]"
)


def reject_control_characters(text: str) -> str:
    if CONTROL_CHARACTERS.search(text):
        raise ValueError("Control characters aren't allowed")
    return text


PlainText = AfterValidator(reject_control_characters)

Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    PlainText,
]
Body = Annotated[str, StringConstraints(max_length=10_000), PlainText]
# Tidied before it's checked, so " Work " becomes "work". 50 matches the tags table.
TagName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, min_length=1, max_length=50
    ),
    PlainText,
]


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    body: Body = ""
    tags: list[TagName] = Field(default_factory=list, max_length=10)


class NoteUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    body: Body | None = None
    tags: list[TagName] | None = Field(default=None, max_length=10)


class Note(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    body: str
    tags: list[str]
    created_at: datetime
    updated_at: datetime

    @field_validator("tags", mode="before")
    @classmethod
    def tag_names(cls, tags: Any) -> Any:
        # From the database, tags arrive as TagRow objects. Keep just their names.
        return sorted(tag if isinstance(tag, str) else tag.name for tag in tags)


class NotePage(BaseModel):
    items: list[Note]
    next_cursor: str | None
