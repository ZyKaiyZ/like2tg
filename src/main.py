from __future__ import annotations

import asyncio
import contextlib
import signal

from loguru import logger

from config import Settings
from container import AppContainer
from scheduler import Scheduler


async def _amain():
    settings = Settings()  # type: ignore[call-arg]
    container = AppContainer.from_settings(settings)
    scheduler = Scheduler(
        service=container.sync_service,
        poll_interval_seconds=float(settings.CHECK_INTERVAL),
    )

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(sig, scheduler.stop)

    logger.info(
        "like2tg scheduler | interval={}s, limit={}, max_per_run={}, delay={}s",
        settings.CHECK_INTERVAL,
        settings.DEFAULT_FETCH_LIMIT,
        settings.DEFAULT_MAX_PUBLISH_PER_RUN,
        settings.DEFAULT_PUBLISH_INTERVAL_SECONDS,
    )
    try:
        await scheduler.run()
    finally:
        logger.info("like2tg scheduler stopped")


if __name__ == "__main__":
    asyncio.run(_amain())
