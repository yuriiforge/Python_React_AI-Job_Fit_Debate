import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import URL

from tests.conftest import ALEMBIC_INI


def test_migrations_match_the_models(test_database: URL, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", test_database.render_as_string(hide_password=False))

    command.check(Config(ALEMBIC_INI))  # raises if a migration is missing
