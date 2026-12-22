"""row-level security for tags, profiles, note_tags and alembic_version

Revision ID: 7980c6789313
Revises: 12a11c7c70dd
Create Date: 2026-12-22 13:33:37.215639

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7980c6789313"
down_revision: str | Sequence[str] | None = "12a11c7c70dd"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("alter table tags enable row level security")
    op.execute(
        """
        create policy "Users can read their own tags" on tags
        for select to authenticated
        using (owner_id = (select auth.uid()))
        """
    )
    op.execute(
        """
        create policy "Users can add their own tags" on tags
        for insert to authenticated
        with check (owner_id = (select auth.uid()))
        """
    )
    op.execute(
        """
        create policy "Users can change their own tags" on tags
        for update to authenticated
        using (owner_id = (select auth.uid()))
        with check (owner_id = (select auth.uid()))
        """
    )
    op.execute(
        """
        create policy "Users can delete their own tags" on tags
        for delete to authenticated
        using (owner_id = (select auth.uid()))
        """
    )

    op.execute("alter table profiles enable row level security")
    op.execute(
        """
        create policy "Users can read their own profile" on profiles
        for select to authenticated
        using (id = (select auth.uid()))
        """
    )
    op.execute(
        """
        create policy "Users can add their own profile" on profiles
        for insert to authenticated
        with check (id = (select auth.uid()))
        """
    )

    op.execute("alter table note_tags enable row level security")
    op.execute(
        """
        create policy "Users can read the links on their own notes" on note_tags
        for select to authenticated
        using (exists (
            select 1 from notes
            where notes.id = note_tags.note_id
            and notes.owner_id = (select auth.uid())
        ))
        """
    )
    op.execute(
        """
        create policy "Users can link their own notes and tags" on note_tags
        for insert to authenticated
        with check (
            exists (
                select 1 from notes
                where notes.id = note_tags.note_id
                and notes.owner_id = (select auth.uid())
            )
            and exists (
                select 1 from tags
                where tags.id = note_tags.tag_id
                and tags.owner_id = (select auth.uid())            
            )
        )
        """
    )
    op.execute(
        """
        create policy "Users can unlink their own notes" on note_tags
        for delete to authenticated
        using (exists (
            select 1 from notes
            where notes.id = note_tags.note_id
            and notes.owner_id = (select auth.uid())
        ))
        """
    )

    op.execute("alter table alembic_version enable row level security")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("alter table alembic_version disable row level security")

    op.execute('drop policy "Users can unlink their own notes" on note_tags')
    op.execute('drop policy "Users can link their own notes and tags" on note_tags')
    op.execute('drop policy "Users can read the links on their own notes" on note_tags')
    op.execute("alter table note_tags disable row level security")

    op.execute('drop policy "Users can add their own profile" on profiles')
    op.execute('drop policy "Users can read their own profile" on profiles')
    op.execute("alter table profiles disable row level security")

    op.execute('drop policy "Users can delete their own tags" on tags')
    op.execute('drop policy "Users can change their own tags" on tags')
    op.execute('drop policy "Users can add their own tags" on tags')
    op.execute('drop policy "Users can read their own tags" on tags')
    op.execute("alter table tags disable row level security")
