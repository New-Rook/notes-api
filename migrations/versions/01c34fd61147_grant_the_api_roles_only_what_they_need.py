"""grant the api roles only what they need

Revision ID: 01c34fd61147
Revises: 593d33e99644
Create Date: 2026-12-21 14:15:05.347455

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "01c34fd61147"
down_revision: str | Sequence[str] | None = "593d33e99644"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "revoke all on all tables in schema public "
        "from anon, authenticated, service_role"
    )
    op.execute(
        "alter default privileges for role postgres in schema public "
        "revoke all on tables from anon, authenticated, service_role"
    )
    op.execute(
        "grant select, insert, update, delete on notes, tags, note_tags "
        "to authenticated"
    )
    op.execute("grant select, insert on profiles to authenticated")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("revoke all on notes, tags, note_tags, profiles from authenticated")
