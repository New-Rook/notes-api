import psycopg
import pytest

from notes_api.db import ADMIN_DATABASE_URL, DATABASE_URL


@pytest.mark.db
def test_every_table_has_row_level_security() -> None:
    with psycopg.connect(ADMIN_DATABASE_URL.replace("+psycopg", "")) as conn:
        rows = conn.execute(
            "select tablename from pg_tables"
            " where schemaname = 'public' and not rowsecurity"
            " order by tablename"
        ).fetchall()
    assert rows == []


@pytest.mark.db
def test_every_policy_is_for_signed_in_users() -> None:
    with psycopg.connect(ADMIN_DATABASE_URL.replace("+psycopg", "")) as conn:
        rows = conn.execute(
            "select tablename, policyname from pg_policies"
            " where schemaname = 'public' and roles <> '{authenticated}'"
        ).fetchall()
    assert rows == []


@pytest.mark.db
def test_the_api_login_cannot_skip_row_level_security() -> None:
    with psycopg.connect(DATABASE_URL.replace("+psycopg", "")) as conn:
        row = conn.execute(
            "select rolsuper or rolbypassrls, exists ("
            " select 1 from pg_tables"
            " where schemaname = 'public' and tableowner = current_user"
            ") from pg_roles where rolname = current_user"
        ).fetchone()
    assert row == (False, False)
