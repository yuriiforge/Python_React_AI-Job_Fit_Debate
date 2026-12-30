import asyncio
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.db import Base
from app.main import create_app

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the developer's .env file and shell variables out of every test."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for field in Settings.model_fields:
        monkeypatch.delenv(field.upper(), raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")  # never connected to


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(Settings())) as test_client:
        yield test_client


async def run_sql(url: URL, *statements: str) -> None:
    engine = create_async_engine(url, isolation_level="AUTOCOMMIT", connect_args={"timeout": 5})
    try:
        async with engine.connect() as connection:
            for statement in statements:
                await connection.execute(text(statement))
    finally:
        await engine.dispose()


@pytest.fixture(scope="session")
def test_database() -> URL:
    """A separate, freshly migrated "<name>_test" database next to the one from .env."""
    try:
        dev_url = Settings().sqlalchemy_url
    except ValidationError:
        pytest.skip("database tests need DATABASE_URL in .env")
    # The dev database is only used to connect. Everything below touches the test one.
    test_url = dev_url.set(database=f"{dev_url.database}_test")
    try:
        asyncio.run(
            run_sql(
                dev_url,
                f'DROP DATABASE IF EXISTS "{test_url.database}" WITH (FORCE)',
                f'CREATE DATABASE "{test_url.database}"',
            )
        )
    except (OSError, TimeoutError):
        pytest.skip("database tests need a running database: docker compose up -d --wait db")

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", test_url.render_as_string(hide_password=False))
        command.upgrade(Config(ALEMBIC_INI), "head")
    return test_url


@pytest.fixture
def db_client(test_database: URL, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """An API client with a real, empty database."""
    tables = ", ".join(f'"{name}"' for name in Base.metadata.tables)
    asyncio.run(run_sql(test_database, f"TRUNCATE {tables} CASCADE"))
    monkeypatch.setenv("DATABASE_URL", test_database.render_as_string(hide_password=False))
    with TestClient(create_app(Settings())) as test_client:
        yield test_client
