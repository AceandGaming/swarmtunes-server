from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import and_
from sqlalchemy.orm import Session

from st.core.service import Service
from st.database.relationships import (
    UserPlaylist,
    UserPlaylistRole,
)

from .playlist import Playlist, PlaylistType

if TYPE_CHECKING:
    from st.features.user.user import User


class PlaylistService(Service[Playlist]):
    def __init__(self, db: Session):
        super().__init__(db, Playlist)

    def get_of_user(self, user: "User") -> list[UserPlaylist]:
        return (
            self.query()
            .join(Playlist.users)
            .with_entities(UserPlaylist)
            .filter(UserPlaylist.user_id == user.id)
            .order_by(
                UserPlaylist.user_order.is_(None).asc(),
                UserPlaylist.user_order.asc(),
                UserPlaylist.date_added.desc(),
            )
            .all()
        )

    def get_in_user(self, user: "User", id: UUID) -> UserPlaylist | None:
        return (
            self.query()
            .join(Playlist.users)
            .with_entities(UserPlaylist)
            .filter(UserPlaylist.user_id == user.id)
            .filter(Playlist.id == id)
            .first()
        )

    def get_many_in_user(
        self, user: "User", ids: list[UUID]
    ) -> list[UserPlaylist]:
        return (
            self.query()
            .join(Playlist.users)
            .with_entities(UserPlaylist)
            .filter(UserPlaylist.user_id == user.id)
            .filter(Playlist.id.in_(ids))
            .all()
        )

    def ensure_liked_songs_playlist(self, user: "User"):
        playlist = (
            self.query()
            .filter(
                self._model.type == PlaylistType.LIKED_SONGS,
                self._model.users.any(
                    and_(
                        UserPlaylist.user_id == user.id,
                        UserPlaylist.role == UserPlaylistRole.OWNER,
                    )
                ),
            )
            .first()
        )

        if playlist is None:
            playlist = Playlist(
                title="Liked Songs",
                type=PlaylistType.LIKED_SONGS,
                custom_artwork="liked_songs",
            )
            playlist.add_user(user, UserPlaylistRole.OWNER)
            self.add(playlist)

        return playlist

    def get_owner(self, playlist: Playlist) -> UserPlaylist | None:
        return (
            self.query()
            .filter(Playlist.id == playlist.id)
            .join(Playlist.users)
            .filter(UserPlaylist.role.is_(UserPlaylistRole.OWNER))
            .with_entities(UserPlaylist)
            .first()
        )
