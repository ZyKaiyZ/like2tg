import html
from typing import Final

from telegram import Bot, InputMediaPhoto, InputMediaVideo
from telegram.constants import ParseMode

from models import MediaItem, MediaType, SocialPost

_MAX_MEDIA_GROUP_SIZE: Final[int] = 10


class TelegramPublisher:
    def __init__(self, bot: Bot, chat_id: int | str, thread_id: int | None = None):
        self._bot: Final[Bot] = bot
        self._chat_id: Final[int | str] = chat_id
        self._thread_id: Final[int | None] = thread_id

    async def publish(self, post: SocialPost):
        """
        Publish a social post to the Telegram chat.
        Args:
            post (SocialPost): The social post to publish.
        """
        full_text = self._build_full_text(post)

        if not post.media:
            await self._send_text(full_text)
            return

        await self._send_media_group(post.media, full_text)

    async def notify(self, message: str):
        """
        Notify the Telegram chat with a message.
        Args:
            message (str): The message to send.
        """
        await self._send_text(message)

    async def _send_text(self, text: str):
        await self._bot.send_message(
            chat_id=self._chat_id,
            text=text,
            message_thread_id=self._thread_id,
            parse_mode=ParseMode.HTML,
        )

    async def _send_media_group(self, media: list[MediaItem], caption: str):
        for start in range(0, len(media), _MAX_MEDIA_GROUP_SIZE):
            chunk = media[start : start + _MAX_MEDIA_GROUP_SIZE]
            group_caption = caption if start == 0 else None
            inputs = [
                self._to_input_media(item, caption=group_caption if idx == 0 else None)
                for idx, item in enumerate(chunk)
            ]
            await self._bot.send_media_group(
                chat_id=self._chat_id,
                media=inputs,
                message_thread_id=self._thread_id,
            )

    def _to_input_media(self, item: MediaItem, caption: str | None = None) -> InputMediaPhoto | InputMediaVideo:
        media_cls = InputMediaPhoto if item.type == MediaType.PHOTO else InputMediaVideo
        return media_cls(
            media=str(item.url),
            caption=caption,
            parse_mode=ParseMode.HTML if caption else None,
        )

    def _build_full_text(self, post: SocialPost) -> str:
        safe_author = html.escape(post.author)
        safe_text = html.escape(post.text)
        body = f"\n\n{safe_text}" if safe_text else ""
        return f'<b>{safe_author}</b>{body}\n\n<a href="{post.url}">原文連結</a>'
