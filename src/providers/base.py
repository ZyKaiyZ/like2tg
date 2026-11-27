from typing import Protocol

from models import Platform, SocialPost


class BaseProvider(Protocol):
    """
    Base class for social media providers
    """

    @property
    def platform(self) -> Platform: ...

    async def fetch_likes(self, limit: int = 20) -> list[SocialPost]: ...
