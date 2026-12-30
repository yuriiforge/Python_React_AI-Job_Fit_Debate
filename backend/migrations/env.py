import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection

import app.cv.models  # noqa: F401  (registers the tables)
from app.config import Settings
from app.db import Base, create_engine

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def connect_and_run() -> None:
    engine = create_engine(Settings())
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline mode (--sql) is not supported")
asyncio.run(connect_and_run())
