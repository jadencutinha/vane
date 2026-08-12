"""Typed application configuration loaded from the environment and .env."""

from __future__ import annotations

from functools import lru_cache

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PAPER_BASE_URL = "https://paper-api.alpaca.markets"
LIVE_BASE_URL = "https://api.alpaca.markets"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    alpaca_api_key: SecretStr = Field(
        validation_alias=AliasChoices("ALPACA_API_KEY", "APCA_API_KEY_ID"),
    )
    alpaca_secret_key: SecretStr = Field(
        validation_alias=AliasChoices("ALPACA_SECRET_KEY", "APCA_API_SECRET_KEY"),
    )
    alpaca_paper: bool = Field(
        default=True,
        validation_alias=AliasChoices("ALPACA_PAPER", "VANE_PAPER"),
    )
    log_level: str = Field(
        default="INFO",
        validation_alias=AliasChoices("VANE_LOG_LEVEL", "LOG_LEVEL"),
    )

    @property
    def alpaca_base_url(self) -> str:
        return PAPER_BASE_URL if self.alpaca_paper else LIVE_BASE_URL


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
