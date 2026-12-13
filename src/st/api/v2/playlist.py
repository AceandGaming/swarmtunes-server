import unicodedata
from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from st.core.config import get_config
from st.database.dependencies import get_db
from st.database.relationships import PlaylistSong, UserPlaylistRole
from st.features.playlist import (
    Playlist,
    create_playlist_service,
    to_network_v2,
)
from st.features.session import Token
from st.features.song import create_song_service
from st.general.search import search as search_objects
from st.general.search import song_search_objects

from .shared import APIException, auth_required

playlist_router = APIRouter()


def validate_playlist_title(name: str):
    config = get_config()

    name = unicodedata.normalize("NFKC", name)
    name = "".join(
        c for c in name if not unicodedata.category(c).startswith("C")
    )
    name = name.strip()

    if len(name) > config.playlist_max_name_length or len(name) <= 0:
        APIException("INVALID_PLAYLIST_NAME", "Invalid playlist name")
    return name


@playlist_router.get("/")
def get_playlists(
    ids: list[UUID] = Query(None, alias="id"),
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)

    if ids:
        playlists = service.get_many_in_user(token.user, ids)
    else:
        playlists = service.get_of_user(token.user)

    return [to_network_v2(item.playlist) for item in playlists]


class ReorderPlaylistRequest(BaseModel):
    order: list[UUID] = []


@playlist_router.put("/order")
def reorder_playlists(
    req: ReorderPlaylistRequest,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)

    user_playlists = service.get_of_user(token.user)

    if len(req.order) != len(user_playlists):
        raise APIException(
            "PLAYLIST_ORDER_MISMATCH",
            "Length of order does not match number of playlists",
            400,
        )
    if set(req.order) != {item.playlist.id for item in user_playlists}:
        raise APIException(
            "PLAYLIST_ORDER_MISMATCH",
            "Ids in order does not match ids of playlists",
            400,
        )

    for user_playlist in user_playlists:
        user_playlist.user_order = req.order.index(user_playlist.playlist.id)


@playlist_router.get("/{id}")
def get_playlist(
    id: UUID, token: Token = Depends(auth_required), db=Depends(get_db)
):
    service = create_playlist_service(db)

    item = service.get_in_user(token.user, id)
    if not item:
        raise APIException("PLAYLIST_NOT_FOUND", "Playlist not found", 404)

    return to_network_v2(item.playlist)


class NewPlaylistRequest(BaseModel):
    title: str
    songIds: list[UUID] = []


@playlist_router.post("/")
def new_playlist(
    req: NewPlaylistRequest,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)
    song_service = create_song_service(db)
    config = get_config()

    if len(token.user.playlists) > config.user_max_playlists:
        raise APIException(
            "PLAYLIST_LIMIT_REACHED", "User has reached playlist limit"
        )

    title = validate_playlist_title(req.title)
    songs = song_service.get_many(req.songIds)

    playlist = Playlist(title=title)
    playlist.add_user(token.user, UserPlaylistRole.OWNER)
    for song in songs:
        playlist.add_song(song)

    service.add(playlist)
    return to_network_v2(playlist)


@playlist_router.delete("/{id}")
def delete_playlist(
    id: UUID, token: Token = Depends(auth_required), db=Depends(get_db)
):
    service = create_playlist_service(db)
    item = service.get_in_user(token.user, id)
    if not item:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )
    playlist = item.playlist
    if playlist.protected:
        raise APIException(
            "PLAYLIST_IS_PROTECTED", "Playlist is protected", status_code=403
        )

    service.delete(playlist)


@playlist_router.get("/{id}/songs")
def get_songs(
    id: UUID,
    token: Token = Depends(auth_required),
    db: Session = Depends(get_db),
):
    service = create_playlist_service(db)

    user_playlist = service.get_in_user(token.user, id)
    if not user_playlist:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )

    items = (
        db.query(PlaylistSong)
        .filter(PlaylistSong.playlist_id == id)
        .order_by(
            PlaylistSong.user_order.is_(None).asc(),
            PlaylistSong.user_order.asc(),
            PlaylistSong.date_added.desc(),
        )
        .with_entities(PlaylistSong.song_id, PlaylistSong.date_added)
        .all()
    )

    return [
        {
            "songId": str(item[0]),
            "dateAdded": str(item[1]),
        }
        for item in items
    ]


@playlist_router.get("/{id}/search")
def search_songs(
    id: UUID,
    q: str,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)

    user_playlist = service.get_in_user(token.user, id)
    if not user_playlist:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )

    playlist = user_playlist.playlist

    objects = song_search_objects([i.song for i in playlist.songs])
    results = search_objects(objects, q)

    playlist_songs = {item.song.id: item for item in playlist.songs}

    return [
        {
            "songId": str(result.id),
            "dateAdded": str(playlist_songs[result.id].date_added),
        }
        for result in results
        if result.id in playlist_songs
    ]


class PlaylistSongUpdateRequest(BaseModel):
    songIds: list[UUID]


@playlist_router.post("/{id}/songs")
def add_songs(
    id: UUID,
    req: PlaylistSongUpdateRequest,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)
    user_playlist = service.get_in_user(token.user, id)
    if not user_playlist:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )

    songs_service = create_song_service(db)
    songs = songs_service.get_many(req.songIds)

    for song in songs:
        user_playlist.playlist.add_song(song)


@playlist_router.post("/{id}/songs/remove")
def remove_songs(
    id: UUID,
    req: PlaylistSongUpdateRequest,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)
    playlist = service.get_in_user(token.user, id)
    if not playlist:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )

    songs_service = create_song_service(db)
    songs = songs_service.get_many(req.songIds)

    for song in songs:
        playlist.playlist.remove_song(song)


@playlist_router.delete("/{id}/songs/{song_id}")
def remove_song(
    id: UUID,
    song_id: UUID,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)
    user_playlist = service.get_in_user(token.user, id)
    if not user_playlist:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )

    songs_service = create_song_service(db)
    song = songs_service.get(song_id)
    if not song:
        raise APIException("SONG_NOT_FOUND", "Song not found", status_code=404)

    user_playlist.playlist.remove_song(song)


class PlaylistSongReorderRequest(BaseModel):
    order: list[UUID]


@playlist_router.put("/{id}/songs/order")
def reorder_playlist(
    id: UUID,
    req: PlaylistSongReorderRequest,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)

    user_playlist = service.get_in_user(token.user, id)
    if not user_playlist:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )

    playlist_songs = user_playlist.playlist.songs

    if len(req.order) != len(playlist_songs):
        raise APIException(
            "SONG_ORDER_MISMATCH",
            "Length of order does not match length of songs in playlist",
            400,
        )
    if set(req.order) != {item.song_id for item in playlist_songs}:
        raise APIException(
            "SONG_ORDER_MISMATCH",
            "Ids in order does not match ids of songs",
            400,
        )

    for playlist_song in playlist_songs:
        playlist_song.user_order = req.order.index(playlist_song.song_id)


class PatchPlaylistRequest(BaseModel):
    title: str | None


@playlist_router.patch("/{id}")
def patch_playlist(
    id: UUID,
    req: PatchPlaylistRequest,
    token: Token = Depends(auth_required),
    db=Depends(get_db),
):
    service = create_playlist_service(db)

    user_playlist = service.get_in_user(token.user, id)
    if not user_playlist:
        raise APIException(
            "PLAYLIST_NOT_FOUND", "Playlist not found", status_code=404
        )
    playlist = user_playlist.playlist

    if req.title:
        playlist.title = validate_playlist_title(req.title)

    return to_network_v2(playlist)
