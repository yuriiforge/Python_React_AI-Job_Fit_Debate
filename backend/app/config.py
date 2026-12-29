from enum import StrEnum
from pathlib import Path
from typing import Self

from pydantic import Field, HttpUrl, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class AppEnv(StrEnum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class LlmMode(StrEnum):
    REAL = "real"
    MOCK = "mock"
    AUTO = "auto"


class Settings(BaseSettings):
    """App configuration, read from environment variables and the root .env file.

    Building this object validates everything, so a bad configuration stops the app at startup.
    """

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # "KEY=" in .env means "not set"
        extra="ignore",  # .env also holds values for other tools, such as Docker Compose
        hide_input_in_errors=True,  # a validation error must never print a secret
    )

    app_env: AppEnv = AppEnv.DEVELOPMENT
    access_key: SecretStr | None = None

    llm_mode: LlmMode = LlmMode.AUTO
    anthropic_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    deepseek_api_key: SecretStr | None = None
    deepseek_base_url: HttpUrl = HttpUrl("https://api.deepseek.com")

    judge_model: str = "claude-opus-5-6"
    openai_model: str | None = None
    deepseek_model: str | None = None

    agent_max_steps: int = Field(default=8, ge=1, le=50)
    debate_max_cost_usd: float = Field(default=0.5, gt=0, allow_inf_nan=False)
    llm_daily_budget_usd: float = Field(default=1.0, gt=0, allow_inf_nan=False)

    @property
    def missing_api_keys(self) -> list[str]:
        keys = {
            "ANTHROPIC_API_KEY": self.anthropic_api_key,
            "OPENAI_API_KEY": self.openai_api_key,
            "DEEPSEEK_API_KEY": self.deepseek_api_key,
        }
        return [name for name, value in keys.items() if value is None]

    @property
    def use_real_llms(self) -> bool:
        """All providers are real or all are mocked, so a debate never mixes the two."""
        if self.llm_mode is LlmMode.AUTO:
            return not self.missing_api_keys
        return self.llm_mode is LlmMode.REAL

    @model_validator(mode="after")
    def check_real_mode_is_complete(self) -> Self:
        if not self.use_real_llms:
            return self
        missing = self.missing_api_keys
        if self.openai_model is None:
            missing.append("OPENAI_MODEL")
        if self.deepseek_model is None:
            missing.append("DEEPSEEK_MODEL")
        if missing:
            raise ValueError(f"real LLM calls need these variables: {', '.join(missing)}")
        return self

    @model_validator(mode="after")
    def check_production_has_access_key(self) -> Self:
        if self.app_env is AppEnv.PRODUCTION and self.access_key is None:
            raise ValueError("ACCESS_KEY is required when APP_ENV=production")
        return self

    @model_validator(mode="after")
    def check_debate_cap_fits_daily_budget(self) -> Self:
        if self.debate_max_cost_usd > self.llm_daily_budget_usd:
            raise ValueError("DEBATE_MAX_COST_USD must not exceed LLM_DAILY_BUDGET_USD")
        return self
