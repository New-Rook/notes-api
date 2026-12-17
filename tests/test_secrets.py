from pathlib import Path

from notes_api import admin


def test_only_admin_py_uses_the_secret_key() -> None:
    root = Path(admin.__file__).parents[2]
    users = {
        path.relative_to(root).as_posix()
        for folder in ("src", "scripts", "migrations")
        for path in (root / folder).rglob("*.py")
        if "supabase_secret_key" in path.read_text().lower()
    }
    assert users == {"src/notes_api/settings.py", "src/notes_api/admin.py"}
