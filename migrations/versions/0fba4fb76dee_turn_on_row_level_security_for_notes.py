"""turn on row-level security for notes

Revision ID: 0fba4fb76dee
Revises: 01c34fd61147
Create Date: 2026-12-21 23:23:49.366183

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0fba4fb76dee"
down_revision: str | Sequence[str] | None = "01c34fd61147"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("alter table notes enable row level security")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("alter table notes disable row level security")
