import asyncio
from typing import Final

from exceptions import AuthExpiredError, RateLimitError
from models import Platform, SocialPost
from providers import BaseProvider
from publishers import BasePublisher
from repositories import StateRepository


class SyncService:
    def __init__(
        self,
        providers: list[BaseProvider],
        publisher: BasePublisher,
        state_repo: StateRepository,
        limit: int,
        max_publish_per_run: int,
        publish_interval_seconds: float,
    ):
        self._providers: Final[list[BaseProvider]] = providers
        self._publisher: Final[BasePublisher] = publisher
        self._state_repo: Final[StateRepository] = state_repo
        self._limit: Final[int] = limit
        self._max_publish_per_run: Final[int] = max_publish_per_run
        self._publish_interval_seconds: Final[float] = publish_interval_seconds
        self._expired_notified: set[Platform] = set()

    async def sync_all(self):
        """
        Synchronize likes from all configured providers.
        This method iterates through each provider and fetches the latest liked posts,
        publishing any new posts that have not been previously sent.
        Any authentication errors or rate limit issues are handled appropriately.
        """
        for provider in self._providers:
            await self._sync_provider(provider)

    async def _sync_provider(self, provider: BaseProvider):
        platform = provider.platform

        try:
            posts = await provider.fetch_likes(limit=self._limit)
        except AuthExpiredError:
            await self._handle_auth_expired(platform)
            return
        except RateLimitError:
            return

        self._expired_notified.discard(platform)

        if not await self._state_repo.is_initialized(platform):
            await self._initialize_platform(platform, posts)
            return

        await self._publish_new_posts(posts)

    async def _initialize_platform(self, platform: Platform, posts: list[SocialPost]):
        keys = [post.unique_key for post in posts]
        if keys:
            await self._state_repo.mark_sent(keys)
        await self._state_repo.mark_initialized(platform)
        await self._publisher.notify(
            f"✅ {platform.value.upper()} initialized, future likes will be synced automatically."
        )

    async def _publish_new_posts(self, posts: list[SocialPost]):
        published_count = 0

        for post in reversed(posts):
            if published_count >= self._max_publish_per_run:
                break
            if await self._state_repo.has_sent(post.unique_key):
                continue

            await self._publisher.publish(post)
            await self._state_repo.mark_sent([post.unique_key])
            published_count += 1

            if published_count < self._max_publish_per_run and self._publish_interval_seconds > 0:
                await asyncio.sleep(self._publish_interval_seconds)

    async def _handle_auth_expired(self, platform: Platform):
        if platform in self._expired_notified:
            return
        self._expired_notified.add(platform)
        await self._publisher.notify(
            f"⚠️ {platform.value.upper()} authentication has expired, please update your cookies."
        )
