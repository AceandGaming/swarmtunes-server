from typing import Literal, TypedDict

from st.features.artist.api import NetworkArtistV2


class NetworkSongV1(TypedDict):
    id: str
    title: str
    artist: str
    artists: list[str]
    singers: list[str]
    cover: str | None
    coverArt: str | None  # same as above
    date: str
    isOriginal: bool
    youtubeId: str | None
    seconds: int


class NetworkSongV2(TypedDict):
    id: str
    title: str
    titleOriginal: str | None

    artists: list[NetworkArtistV2]
    singers: list[NetworkArtistV2]
    type: Literal["original", "collab", "cover", "mashup", "concert"]

    dateReleased: str
    seconds: int

    artworks: dict[str, str]

    playable: bool
    audioType: str
    audioId: str
    drmProtected: bool
