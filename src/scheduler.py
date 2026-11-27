from __future__ import annotations

import asyncio
from typing import Final

from loguru import logger

from services.sync import SyncService


class Scheduler:
    def __init__(self, service: SyncService, poll_interval_seconds: float):
        self._service: Final[SyncService] = service
        self._poll_interval_seconds: Final[float] = poll_interval_seconds
        self._stop_event: Final[asyncio.Event] = asyncio.Event()

    def stop(self):
        self._stop_event.set()

    async def run(self):
        while not self._stop_event.is_set():
            try:
                await self._service.sync_all()
            except Exception:
                logger.exception("Error occurred during sync cycle")

            if self._stop_event.is_set():
                break

            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self._poll_interval_seconds,
                )
            except TimeoutError:
                continue
