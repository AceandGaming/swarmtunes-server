from sqlalchemy.orm import Session

from st.core.service import Service

from . import events  # IMPORTANT
from .album import Album, AlbumType
from .convert import to_network_v1, to_network_v2


def create_album_service(db: Session):
    return Service(db, Album)


__all__ = ["Album", "AlbumType", "to_network_v1", "to_network_v2"]
