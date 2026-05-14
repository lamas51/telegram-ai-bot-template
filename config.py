from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    telegram_bot_token: str = Field(..., description="BotFather token, no `bot` prefix.")
    ai_provider: Literal["openai", "anthropic"] = "openai"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None

    openai_model: str = "gpt-4o-mini"
    anthropic_model: str = "claude-sonnet-4-6"

    system_prompt: str = "You are a helpful assistant."
    max_history_messages: int = Field(default=20, ge=2, le=200)
    log_level: str = "INFO"

    def validate_provider(self) -> None:
        if self.ai_provider == "openai" and not self.openai_api_key:
            raise RuntimeError("AI_PROVIDER=openai requires OPENAI_API_KEY.")
        if self.ai_provider == "anthropic" and not self.anthropic_api_key:
            raise RuntimeError("AI_PROVIDER=anthropic requires ANTHROPIC_API_KEY.")


settings = Settings()
settings.validate_provider()
