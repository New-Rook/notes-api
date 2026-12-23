import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Table, pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy.schema import SchemaItem

from notes_api.db import ADMIN_DATABASE_URL
from notes_api.tables import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Use the app's database URL instead of one written in alembic.ini.
# A % in the URL has to be doubled for Alembic's config file format.
config.set_main_option("sqlalchemy.url", ADMIN_DATABASE_URL.replace("%", "%%"))
target_metadata = Base.metadata


def include_object(
    obj: SchemaItem,
    name: str | None,
    type_: str,
    reflected: bool,
    compare_to: SchemaItem | None,
) -> bool:
    # Supabase owns every schema except public. Never create, change or drop
    # anything there, such as the auth.users stub in tables.py.
    if isinstance(obj, Table) and obj.schema not in (None, "public"):
        return False
    return True


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
