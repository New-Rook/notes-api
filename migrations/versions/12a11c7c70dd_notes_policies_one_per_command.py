"""notes policies, one per command

Revision ID: 12a11c7c70dd
Revises: 0fba4fb76dee
Create Date: 2026-12-21 23:31:47.479529

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "12a11c7c70dd"
down_revision: str | Sequence[str] | None = "0fba4fb76dee"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        """
        create policy "Users can read their own notes" on notes
        for select to authenticated
        using (owner_id = (select auth.uid()))
        """
    )
    op.execute(
        """
        create policy "Users can add their own notes" on notes
        for insert to authenticated
        with check (owner_id = (select auth.uid()))
        """
    )
    op.execute(
        """
        create policy "Users can change their own notes" on notes
        for update to authenticated
        using (owner_id = (select auth.uid()))
        with check (owner_id = (select auth.uid()))
        """
    )
    op.execute(
        """
        create policy "Users can delete their own notes" on notes
        for delete to authenticated
        using (owner_id = (select auth.uid()))
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute('drop policy "Users can delete their own notes" on notes')
    op.execute('drop policy "Users can change their own notes" on notes')
    op.execute('drop policy "Users can add their own notes" on notes')
    op.execute('drop policy "Users can read their own notes" on notes')
