from enum import StrEnum
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from st.abstract.id_object import IDObject
from st.database.relationships import (
    PlaylistSong,
    UserPlaylist,
    UserPlaylistRole,
)
from st.database.types import StringValueEnum

if TYPE_CHECKING:
    from st.features.song.song import Song
    from st.features.user.user import User


class PlaylistType(StrEnum):
    USER = "user"
    LIKED_SONGS = "liked_songs"


class Playlist(IDObject):
    __tablename__ = "playlists"

    @property
    def protected(self):
        return self.type != PlaylistType.USER

    title: Mapped[str]
    custom_artwork: Mapped[str | None]

    songs: Mapped[list[PlaylistSong]] = relationship(
        "PlaylistSong",
        order_by=lambda: (
            PlaylistSong.user_order.is_(None).asc(),
            PlaylistSong.user_order.asc(),
            PlaylistSong.date_added.desc(),
        ),
        cascade="all, delete-orphan",
    )
    type: Mapped[PlaylistType] = mapped_column(
        StringValueEnum(PlaylistType), default=PlaylistType.USER
    )

    seconds: Mapped[float] = mapped_column(default=0)
    artworks: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)

    users: Mapped[list["UserPlaylist"]] = relationship(
        UserPlaylist,
        order_by=lambda: (
            UserPlaylist.user_order.is_(None).asc(),
            UserPlaylist.user_order.asc(),
            UserPlaylist.date_added.desc(),
        ),
        back_populates="playlist",
    )

    def add_song(self, song: "Song"):
        self.songs.append(PlaylistSong(song=song))

    def remove_song(self, song: "Song"):
        for s in self.songs:
            if s.song == song:
                self.songs.remove(s)
                break

    def add_user(
        self, user: "User", role: UserPlaylistRole = UserPlaylistRole.VIEWER
    ):
        self.users.append(UserPlaylist(user=user, role=role))
