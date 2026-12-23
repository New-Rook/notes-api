"""give the api a login of its own

Revision ID: 68baf6e96822
Revises: 7980c6789313
Create Date: 2026-12-23 19:52:11.835938

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "68baf6e96822"
down_revision: str | Sequence[str] | None = "7980c6789313"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("create role notes_api with login noinherit")
    op.execute("grant authenticated to notes_api")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("drop role notes_api")
