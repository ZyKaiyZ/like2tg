import html
import tempfile
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import IO, Final

from loguru import logger
from telegram import Bot, InputMediaPhoto, InputMediaVideo, LinkPreviewOptions
from telegram.constants import ParseMode
from telegram.error import BadRequest

from models import MediaItem, MediaType, SocialPost
from utils import download_media_file

_MAX_MEDIA_GROUP_SIZE: Final[int] = 10
_MAX_UPLOAD_BYTES: Final[int] = 49 * 1024 * 1024
_WEBPAGE_CURL_FAILED_ERROR: Final[str] = "webpage_curl_failed"

type MediaSource = str | Path | IO[bytes] | bytes


class TelegramPublisher:
    def __init__(
        self,
        bot: Bot,
        chat_id: int | str,
        thread_id: int | None = None,
        download_timeout: float = 30.0,
    ):
        self._bot: Final[Bot] = bot
        self._chat_id: Final[int | str] = chat_id
        self._thread_id: Final[int | None] = thread_id
        self._download_timeout: Final[float] = download_timeout

    async def publish(self, post: SocialPost):
        full_text = self._build_full_text(post)
        if not post.media:
            await self._send_text(full_text)
            return
        await self._send_media_group(post.media, full_text)

    async def notify(self, message: str):
        await self._send_text(message)

    async def _send_text(self, text: str):
        await self._bot.send_message(
            chat_id=self._chat_id,
            text=text,
            message_thread_id=self._thread_id,
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )

    async def _send_media_group(self, media: Sequence[MediaItem], caption: str) -> None:
        for start in range(0, len(media), _MAX_MEDIA_GROUP_SIZE):
            chunk = media[start : start + _MAX_MEDIA_GROUP_SIZE]
            group_caption = caption if start == 0 else None
            await self._send_media_chunk(chunk, group_caption=group_caption, fallback_text=caption)

    async def _send_media_chunk(self, chunk: Sequence[MediaItem], group_caption: str | None, fallback_text: str):
        url_inputs = [
            self._to_input_media(
                item,
                media_source=str(item.url),
                caption=group_caption if idx == 0 else None,
            )
            for idx, item in enumerate(chunk)
        ]

        try:
            await self._bot.send_media_group(
                chat_id=self._chat_id,
                media=url_inputs,
                message_thread_id=self._thread_id,
            )
            return
        except BadRequest as exc:
            if _WEBPAGE_CURL_FAILED_ERROR not in str(exc):
                raise
            logger.warning(f"Media group URL fetch failed ({exc}), trying local download fallback")

        if await self._try_send_downloaded_group(chunk, group_caption):
            return

        logger.warning("Local media fallback failed, falling back to text message")
        await self._send_text(group_caption or fallback_text)

    async def _download_chunk_to_dir(self, chunk: Sequence[MediaItem], tmp_dir: Path) -> list[Path] | None:
        downloaded_files: list[Path] = []
        for idx, item in enumerate(chunk):
            is_video = item.type == MediaType.VIDEO
            suffix = ".mp4" if is_video else ".jpg"
            dest_path = tmp_dir / f"media_{idx}{suffix}"

            local_file = await download_media_file(
                str(item.url),
                dest_path,
                is_video=is_video,
                max_bytes=_MAX_UPLOAD_BYTES,
                timeout=self._download_timeout,
            )
            if local_file is None:
                return None
            downloaded_files.append(local_file)
        return downloaded_files

    async def _upload_local_files(
        self, chunk: Sequence[MediaItem], files: Sequence[Path], group_caption: str | None
    ) -> bool:
        try:
            with ExitStack() as stack:
                inputs = [
                    self._to_input_media(
                        item,
                        media_source=stack.enter_context(path.open("rb")),
                        caption=group_caption if idx == 0 else None,
                    )
                    for idx, (item, path) in enumerate(zip(chunk, files, strict=True))
                ]
                await self._bot.send_media_group(
                    chat_id=self._chat_id,
                    media=inputs,
                    message_thread_id=self._thread_id,
                )
            return True
        except Exception as exc:
            logger.warning(f"Uploading local media group failed: {exc}")
            return False

    async def _try_send_downloaded_group(self, chunk: Sequence[MediaItem], group_caption: str | None) -> bool:
        with tempfile.TemporaryDirectory(prefix="like2tg_") as tmp_dir:
            downloaded_files = await self._download_chunk_to_dir(chunk, Path(tmp_dir))
            if downloaded_files is None:
                return False
            return await self._upload_local_files(chunk, downloaded_files, group_caption)

    def _to_input_media(
        self, item: MediaItem, media_source: MediaSource, caption: str | None = None
    ) -> InputMediaPhoto | InputMediaVideo:
        media_cls = InputMediaPhoto if item.type == MediaType.PHOTO else InputMediaVideo
        return media_cls(
            media=media_source,
            caption=caption,
            parse_mode=ParseMode.HTML if caption else None,
        )

    def _build_full_text(self, post: SocialPost) -> str:
        safe_author = html.escape(post.author)
        safe_text = html.escape(post.text)
        body = f"\n\n{safe_text}" if safe_text else ""
        return f'<b>{safe_author}</b>{body}\n\n<a href="{post.url}">原文連結</a>'
