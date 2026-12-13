from datetime import UTC, datetime, timezone
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Column, ForeignKey, Index, Integer, Table
from sqlalchemy import Uuid as SqlAlchemyUuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from st.database.database import Base

from .types import StringValueEnum, UTCDateTime

if TYPE_CHECKING:
    from st.features.playlist import Playlist
    from st.features.song import Song
    from st.features.user import User

song_artists = Table(
    "song_artists",
    Base.metadata,
    Column(
        "song_id",
        SqlAlchemyUuid,
        ForeignKey("songs.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "artist_id",
        Integer,
        ForeignKey("artists.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

song_singers = Table(
    "song_singers",
    Base.metadata,
    Column(
        "song_id",
        SqlAlchemyUuid,
        ForeignKey("songs.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "artist_id",
        Integer,
        ForeignKey("artists.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class PlaylistSong(Base):
    __tablename__ = "playlist_songs"

    playlist_id: Mapped[UUID] = mapped_column(
        ForeignKey("playlists.id", ondelete="CASCADE"),
        primary_key=True,
    )
    song_id: Mapped[UUID] = mapped_column(
        ForeignKey("songs.id", ondelete="CASCADE"),
        primary_key=True,
    )
    date_added: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    user_order: Mapped[int] = mapped_column(
        Integer,
        nullable=True,
        default=None,
    )

    song: Mapped["Song"] = relationship(back_populates="playlists")
    playlist: Mapped["Playlist"] = relationship(back_populates="songs")


album_songs = Table(
    "album_songs",
    Base.metadata,
    Column(
        "album_id",
        SqlAlchemyUuid,
        ForeignKey("albums.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "song_id",
        SqlAlchemyUuid,
        ForeignKey("songs.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class UserPlaylistRole(StrEnum):
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


class UserPlaylist(Base):
    __tablename__ = "user_playlists"

    playlist_id: Mapped[UUID] = mapped_column(
        ForeignKey("playlists.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    date_added: Mapped[datetime] = mapped_column(
        UTCDateTime,
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    user_order: Mapped[int] = mapped_column(
        Integer,
        nullable=True,
        default=None,
    )
    role: Mapped[UserPlaylistRole] = mapped_column(
        StringValueEnum(UserPlaylistRole),
        nullable=False,
        default=UserPlaylistRole.VIEWER,
    )

    user: Mapped["User"] = relationship(back_populates="playlists")
    playlist: Mapped["Playlist"] = relationship(back_populates="users")

    __table_args__ = (
        Index(
            "uq_user_playlist_owner",
            "playlist_id",
            unique=True,
            sqlite_where=(role == UserPlaylistRole.OWNER),
        ),
    )
