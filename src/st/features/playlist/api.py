from typing import TypedDict


class NetworkPlaylistV1(TypedDict):
    id: str
    title: str
    singers: list[str]
    date: str
    cover: str | None
    songIds: list[str]


class NetworkPlaylistV2(TypedDict):
    id: str
    title: str

    artworks: dict[str, str]
    dateCreated: str
    type: str

    songCount: int
    seconds: int
