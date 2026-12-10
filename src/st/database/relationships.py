from datetime import UTC, datetime, timezone
from enum import StrEnum

from sqlalchemy import Column, ForeignKey, Index, Integer, Table
from sqlalchemy import Uuid as SqlAlchemyUuid
from sqlalchemy.orm import relationship

from st.database.database import Base

from .types import StringValueEnum, UTCDateTime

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

    playlist_id = Column(
        SqlAlchemyUuid,
        ForeignKey("playlists.id", ondelete="CASCADE"),
        primary_key=True,
    )
    song_id = Column(
        SqlAlchemyUuid,
        ForeignKey("songs.id", ondelete="CASCADE"),
        primary_key=True,
    )
    date_added = Column(
        UTCDateTime, nullable=False, default=lambda: datetime.now(UTC)
    )
    user_order = Column(Integer, nullable=False, default=0)

    song = relationship("Song", back_populates="playlists")
    playlist = relationship("Playlist", back_populates="songs")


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

    playlist_id = Column(
        SqlAlchemyUuid,
        ForeignKey("playlists.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id = Column(
        SqlAlchemyUuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    date_added = Column(
        UTCDateTime, nullable=False, default=lambda: datetime.now(UTC)
    )
    user_order = Column(Integer, nullable=False, default=0)
    role = Column(
        StringValueEnum(UserPlaylistRole),
        nullable=False,
        default=UserPlaylistRole.VIEWER,
    )

    user = relationship("User", back_populates="playlists")
    playlist = relationship("Playlist", back_populates="users")

    __table_args__ = (
        Index(
            "uq_user_playlist_owner",
            "playlist_id",
            unique=True,
            sqlite_where=(role == UserPlaylistRole.OWNER),
        ),
    )
