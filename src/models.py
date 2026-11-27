from enum import StrEnum

from pydantic import BaseModel, HttpUrl


class Platform(StrEnum):
    X = "x"
    INSTAGRAM = "instagram"
    THREADS = "threads"


class MediaType(StrEnum):
    PHOTO = "photo"
    VIDEO = "video"
    GIF = "gif"


class MediaItem(BaseModel):
    type: MediaType
    url: HttpUrl


class SocialPost(BaseModel):
    platform: Platform
    post_id: str
    author: str
    url: HttpUrl
    text: str = ""
    media: list[MediaItem] = []

    @property
    def unique_key(self) -> str:
        return f"{self.platform.value}:{self.post_id}"
