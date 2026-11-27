from pathlib import Path
from typing import Final, cast

from pydantic import HttpUrl
from twikit.client.client import Client
from twikit.errors import Forbidden, TooManyRequests, Unauthorized
from twikit.media import MEDIA_TYPE, AnimatedGif, Photo, Stream
from twikit.tweet import Tweet

from exceptions import AuthExpiredError, RateLimitError
from models import MediaItem, MediaType, Platform, SocialPost

from .base import BaseProvider

_DEFAULT_BASE_URL: Final[str] = "https://x.com"
_LIKES_TWEET_TYPE: Final[str] = "Likes"
_MP4_MIME_TYPE: Final[str] = "video/mp4"


class XProvider(BaseProvider):
    def __init__(self, client: Client, cookies_path: Path):
        self._client: Final[Client] = client
        self._cookies_path: Final[Path] = cookies_path
        self._user_id: str | None = None

    @property
    def platform(self) -> Platform:
        return Platform.X

    async def fetch_likes(self, limit: int = 20) -> list[SocialPost]:
        """
        Fetch the latest liked tweets of the authenticated user.
        Args:
            limit (int): The maximum number of liked tweets to fetch. Defaults to 20.
        Returns:
            list[SocialPost]: A list of social posts representing the liked tweets.
        """
        try:
            if self._user_id is None:
                me = await self._client.user()
                self._user_id = me.id

            tweets = await self._client.get_user_tweets(self._user_id, _LIKES_TWEET_TYPE, count=limit)
            self._client.save_cookies(str(self._cookies_path))
        except (Unauthorized, Forbidden) as exc:
            self._user_id = None
            raise AuthExpiredError("X cookies have expired or been revoked.") from exc
        except TooManyRequests as exc:
            raise RateLimitError("X rate limit exceeded.") from exc

        return [self._to_social_post(tweet) for tweet in tweets]

    def _to_social_post(self, tweet: Tweet) -> SocialPost:
        screen_name = tweet.user.screen_name
        return SocialPost(
            platform=self.platform,
            post_id=str(tweet.id),
            author=f"@{screen_name}",
            url=HttpUrl(f"{_DEFAULT_BASE_URL}/{screen_name}/status/{tweet.id}"),
            text=tweet.text or "",
            media=self._extract_media(tweet),
        )

    def _extract_media(self, tweet: Tweet) -> list[MediaItem]:
        media_items: list[MediaItem] = []
        for item in tweet.media:
            converted = self._to_media_item(item)
            if converted is not None:
                media_items.append(converted)
        return media_items

    def _to_media_item(self, item: MEDIA_TYPE) -> MediaItem | None:
        if isinstance(item, Photo):
            return MediaItem(type=MediaType.PHOTO, url=HttpUrl(item.media_url))

        streams = cast(list[Stream], item.streams)
        mp4_streams = [s for s in streams if s.content_type == _MP4_MIME_TYPE]
        if not mp4_streams:
            return None

        best_stream = max(mp4_streams, key=lambda s: s.bitrate or 0)
        mapped_type = MediaType.GIF if isinstance(item, AnimatedGif) else MediaType.VIDEO
        return MediaItem(type=mapped_type, url=HttpUrl(best_stream.url))
