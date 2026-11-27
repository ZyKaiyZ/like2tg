from typing import Protocol

from models import SocialPost


class BasePublisher(Protocol):
    """
    Base class for social media publishers
    """

    async def publish(self, post: SocialPost): ...

    async def notify(self, message: str): ...
