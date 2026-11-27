from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram
    TELEGRAM_BOT_TOKEN: str = Field(min_length=1)
    TELEGRAM_CHAT_ID: str = Field(min_length=1)
    TELEGRAM_THREAD_ID: int | None = None

    # X / Provider
    X_COOKIES_PATH: Path

    # Persistence & Scheduler
    DATABASE_PATH: Path = Path("data/state.db")
    CHECK_INTERVAL: int = Field(default=600, ge=30)
    DEFAULT_FETCH_LIMIT: int = Field(default=20, ge=1, le=100)
    DEFAULT_MAX_PUBLISH_PER_RUN: int = Field(default=5, ge=1, le=50)
    DEFAULT_PUBLISH_INTERVAL_SECONDS: float = Field(default=1.5, ge=0.0)

    # SQLite
    SQLITE_JOURNAL_MODE: str = Field(default="DELETE")
    SQLITE_TIMEOUT: float = Field(default=30.0)
