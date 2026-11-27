from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from telegram import Bot
from twikit.client.client import Client

from config import Settings
from providers import XProvider
from publishers import TelegramPublisher
from repositories import StateRepository
from services.sync import SyncService


def _parse_chat_id(raw: str) -> int | str:
    stripped = raw.strip()
    if stripped.lstrip("-").isdigit():
        return int(stripped)
    return stripped


@dataclass
class AppContainer:
    settings: Settings
    state_repo: StateRepository
    publisher: TelegramPublisher
    x_provider: XProvider
    sync_service: SyncService

    @classmethod
    def from_settings(cls, settings: Settings) -> AppContainer:
        state_repo = StateRepository(
            db_path=Path(settings.DATABASE_PATH),
            journal_mode=settings.SQLITE_JOURNAL_MODE,
            timeout=settings.SQLITE_TIMEOUT,
        )

        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
        publisher = TelegramPublisher(
            bot=bot,
            chat_id=_parse_chat_id(settings.TELEGRAM_CHAT_ID),
            thread_id=settings.TELEGRAM_THREAD_ID,
        )

        x_client = Client(language="en-US")
        cookies_path = Path(settings.X_COOKIES_PATH)
        if cookies_path.exists():
            x_client.load_cookies(str(cookies_path))
        x_provider = XProvider(
            client=x_client,
            cookies_path=cookies_path,
        )

        sync_service = SyncService(
            providers=[x_provider],
            publisher=publisher,
            state_repo=state_repo,
            limit=settings.DEFAULT_FETCH_LIMIT,
            max_publish_per_run=settings.DEFAULT_MAX_PUBLISH_PER_RUN,
            publish_interval_seconds=settings.DEFAULT_PUBLISH_INTERVAL_SECONDS,
        )

        return cls(
            settings=settings,
            state_repo=state_repo,
            publisher=publisher,
            x_provider=x_provider,
            sync_service=sync_service,
        )
