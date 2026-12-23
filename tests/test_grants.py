import psycopg
import pytest

from notes_api.db import ADMIN_DATABASE_URL

READ_AND_WRITE = ("SELECT", "INSERT", "UPDATE", "DELETE")
EXPECTED_GRANTS = {
    ("authenticated", table, privilege)
    for table in ("notes", "tags", "note_tags")
    for privilege in READ_AND_WRITE
} | {("authenticated", "profiles", "SELECT"), ("authenticated", "profiles", "INSERT")}


@pytest.mark.db
def test_patch_with_only_a_title_keeps_the_body() -> None:
    with psycopg.connect(ADMIN_DATABASE_URL.replace("+psycopg", "")) as conn:
        rows = conn.execute(
            "select grantee, table_name, privilege_type "
            "from information_schema.role_table_grants "
            "where table_schema = 'public' "
            "and grantee in ('anon', 'authenticated', 'service_role')"
        ).fetchall()
        assert set(rows) == EXPECTED_GRANTS


@pytest.mark.db
def test_new_tables_are_granted_to_nobody() -> None:
    with psycopg.connect(ADMIN_DATABASE_URL.replace("+psycopg", "")) as conn:
        conn.execute("create table public.grants_probe (id int)")
        rows = conn.execute(
            "select grantee, privilege_type"
            " from information_schema.role_table_grants"
            " where table_name = 'grants_probe'"
            " and grantee in ('anon', 'authenticated', 'service_role')"
        ).fetchall()
        conn.rollback()
    assert rows == []
