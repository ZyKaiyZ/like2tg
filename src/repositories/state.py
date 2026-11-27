import asyncio
import sqlite3
from pathlib import Path
from typing import Final

from models import Platform


class StateRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path: Final[Path] = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self._db_path, timeout=30.0)
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS initialized_platforms (
                    platform TEXT PRIMARY KEY
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sent_posts (
                    unique_key TEXT PRIMARY KEY
                )
                """
            )

    async def is_initialized(self, platform: Platform) -> bool:
        """
        Check if the given platform has been initialized.
        Args:
            platform (Platform): The platform to check.
        Returns:
            bool: True if the platform is initialized, False otherwise.
        """
        return await asyncio.to_thread(self._query_initialized, platform)

    async def mark_initialized(self, platform: Platform):
        """
        Mark the given platform as initialized.
        Args:
            platform (Platform): The platform to mark as initialized.
        """
        await asyncio.to_thread(self._write_initialized, platform)

    async def has_sent(self, unique_key: str) -> bool:
        """
        Check if a post with the given unique key has been sent.
        Args:
            unique_key (str): The unique key of the post.
        Returns:
            bool: True if the post has been sent, False otherwise.
        """
        return await asyncio.to_thread(self._query_has_sent, unique_key)

    async def mark_sent(self, keys: list[str]):
        """
        Mark the posts with the given unique keys as sent.
        Args:
            keys (list[str]): The list of unique keys of the posts to mark as sent.
        """
        if not keys:
            return
        await asyncio.to_thread(self._write_sent_keys, keys)

    def _query_initialized(self, platform: Platform) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT 1 FROM initialized_platforms WHERE platform = ? LIMIT 1",
                (platform.value,),
            )
            return cursor.fetchone() is not None

    def _write_initialized(self, platform: Platform):
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO initialized_platforms (platform) VALUES (?)",
                (platform.value,),
            )

    def _query_has_sent(self, unique_key: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT 1 FROM sent_posts WHERE unique_key = ? LIMIT 1",
                (unique_key,),
            )
            return cursor.fetchone() is not None

    def _write_sent_keys(self, keys: list[str]):
        rows = [(key,) for key in keys]
        with self._connect() as conn:
            conn.executemany(
                "INSERT OR IGNORE INTO sent_posts (unique_key) VALUES (?)",
                rows,
            )
