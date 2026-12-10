from sqlalchemy.orm import Session

from . import events  # IMPORTANT
from .convert import to_network_v1, to_network_v2
from .playlist import Playlist, PlaylistType
from .service import PlaylistService


def create_playlist_service(db: Session):
    return PlaylistService(db)


__all__ = [
    "Playlist",
    "PlaylistType",
    "create_playlist_service",
    "to_network_v1",
    "to_network_v2",
]
