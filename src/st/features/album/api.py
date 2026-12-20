from typing import TypedDict


class NetworkAlbumV1(TypedDict):
    id: str
    date: str
    singers: list[str]
    cover: str | None
    songIds: list[str]


class NetworkAlbumV2(TypedDict):
    id: str

    title: str
    artworks: dict[str, str]
    date: str | None
    disc: int | None

    songCount: int
    seconds: int
