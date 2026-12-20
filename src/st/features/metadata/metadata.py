from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .meta_artist import MetaArtist


class MetadataSource(Enum):
    JSON = "json"
    ID3 = "id3"
    MANUAL = "manual"
    YOUTUBE = "youtube"


@dataclass
class Metadata:
    source: MetadataSource
    title: str
    title_og: str | None
    artists: list[MetaArtist]
    singers: list[MetaArtist]
    date: datetime
    disc: int | None
    hash: str | None  # audio hash
