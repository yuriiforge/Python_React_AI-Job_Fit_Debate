import pytest
from pydantic import ValidationError

from app.config import Settings
from app.main import create_app

REAL_LLM_ENV = {
    "ANTHROPIC_API_KEY": "test-anthropic",
    "OPENAI_API_KEY": "test-openai",
    "DEEPSEEK_API_KEY": "test-deepseek",
    "OPENAI_MODEL": "test-gpt",
    "DEEPSEEK_MODEL": "test-deepseek-model",
}


def set_env(monkeypatch: pytest.MonkeyPatch, env: dict[str, str]) -> None:
    for name, value in env.items():
        monkeypatch.setenv(name, value)


def test_defaults_run_without_any_keys() -> None:
    assert Settings().use_real_llms is False


def test_empty_values_count_as_not_set(monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, dict.fromkeys(REAL_LLM_ENV, "") | {"AGENT_MAX_STEPS": ""})

    settings = Settings()

    assert settings.use_real_llms is False
    assert settings.agent_max_steps == 8


def test_auto_is_real_when_everything_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, REAL_LLM_ENV)

    assert Settings().use_real_llms is True


@pytest.mark.parametrize("key", ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "DEEPSEEK_API_KEY"])
def test_one_missing_key_mocks_all_in_auto_and_fails_in_real(
    monkeypatch: pytest.MonkeyPatch, key: str
) -> None:
    set_env(monkeypatch, REAL_LLM_ENV)
    monkeypatch.delenv(key)

    assert Settings().use_real_llms is False

    monkeypatch.setenv("LLM_MODE", "real")
    with pytest.raises(ValidationError, match=key):
        Settings()


@pytest.mark.parametrize("model", ["OPENAI_MODEL", "DEEPSEEK_MODEL"])
def test_real_calls_need_model_names(monkeypatch: pytest.MonkeyPatch, model: str) -> None:
    set_env(monkeypatch, REAL_LLM_ENV)
    monkeypatch.delenv(model)

    with pytest.raises(ValidationError, match=model):
        Settings()


def test_mock_mode_ignores_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, REAL_LLM_ENV | {"LLM_MODE": "mock"})

    assert Settings().use_real_llms is False


def test_production_requires_access_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(ValidationError, match="ACCESS_KEY"):
        Settings()

    monkeypatch.setenv("ACCESS_KEY", "test-access")
    assert Settings().access_key is not None


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("LLM_MODE", "fake"),
        ("APP_ENV", "staging"),
        ("AGENT_MAX_STEPS", "0"),
        ("DEBATE_MAX_COST_USD", "-1"),
        ("DEBATE_MAX_COST_USD", "5"),  # above the default daily budget
        ("LLM_DAILY_BUDGET_USD", "inf"),
        ("DEEPSEEK_BASE_URL", "not a url"),
        ("DATABASE_URL", ""),
        ("DATABASE_URL", "not a url"),
        ("DATABASE_URL", "mysql://localhost/test"),
        ("DATABASE_URL", "postgresql://localhost"),
    ],
)
def test_bad_value_stops_the_app(monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        create_app()


def test_secrets_are_not_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    set_env(monkeypatch, REAL_LLM_ENV)
    assert "test-anthropic" not in repr(Settings())

    monkeypatch.setenv("AGENT_MAX_STEPS", "0")
    monkeypatch.delenv("OPENAI_MODEL")
    with pytest.raises(ValidationError) as error:
        Settings()
    assert "test-anthropic" not in str(error.value)

    monkeypatch.delenv("AGENT_MAX_STEPS")
    with pytest.raises(ValidationError) as error:
        Settings()
    assert "test-anthropic" not in str(error.value)


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+asyncpg"])
def test_database_url_is_adapted_for_asyncpg(monkeypatch: pytest.MonkeyPatch, scheme: str) -> None:
    monkeypatch.setenv(
        "DATABASE_URL", f"{scheme}://db.example/app?sslmode=require&channel_binding=require"
    )

    url = Settings().sqlalchemy_url

    assert url.render_as_string() == "postgresql+asyncpg://db.example/app?ssl=require"
