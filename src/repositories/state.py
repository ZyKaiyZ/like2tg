import asyncio
import json
import os
import threading
from pathlib import Path
from typing import Final

from models import Platform


class StateRepository:
    def __init__(self, state_path: Path) -> None:
        self.state_path: Final[Path] = state_path
        self._lock: Final[threading.Lock] = threading.Lock()
        self._initialized_platforms: set[str] = set()
        self._sent_posts: set[str] = set()
        self._init_state()

    def _init_state(self) -> None:
        with self._lock:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.state_path.exists():
                self._save_unlocked()
                return

            raw = self.state_path.read_text(encoding="utf-8").strip()
            if not raw:
                self._save_unlocked()
                return

            data = json.loads(raw)
            self._initialized_platforms = set(data.get("initialized_platforms", []))
            self._sent_posts = set(data.get("sent_posts", []))

    def _save_unlocked(self) -> None:
        payload = {
            "initialized_platforms": sorted(self._initialized_platforms),
            "sent_posts": sorted(self._sent_posts),
        }
        tmp_path = self.state_path.with_name(f".{self.state_path.name}.tmp.{os.getpid()}")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(tmp_path, self.state_path)

    async def is_initialized(self, platform: Platform) -> bool:
        return await asyncio.to_thread(self._query_initialized, platform)

    async def mark_initialized(self, platform: Platform) -> None:
        await asyncio.to_thread(self._write_initialized, platform)

    async def has_sent(self, unique_key: str) -> bool:
        return await asyncio.to_thread(self._query_has_sent, unique_key)

    async def mark_sent(self, keys: list[str]) -> None:
        if not keys:
            return
        await asyncio.to_thread(self._write_sent_keys, keys)

    def _query_initialized(self, platform: Platform) -> bool:
        with self._lock:
            return platform.value in self._initialized_platforms

    def _write_initialized(self, platform: Platform) -> None:
        with self._lock:
            if platform.value in self._initialized_platforms:
                return
            self._initialized_platforms.add(platform.value)
            self._save_unlocked()

    def _query_has_sent(self, unique_key: str) -> bool:
        with self._lock:
            return unique_key in self._sent_posts

    def _write_sent_keys(self, keys: list[str]) -> None:
        with self._lock:
            new_keys = [key for key in keys if key not in self._sent_posts]
            if not new_keys:
                return
            self._sent_posts.update(new_keys)
            self._save_unlocked()
