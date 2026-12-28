from sqlalchemy import event
from sqlalchemy.orm import Session

from st.features.artwork.song import get_song_artwork
from st.general.search_cache import invalidate_search_cache

from .song import Song


def refresh_song_metadata(song: Song) -> None:
    song.artworks = {
        artwork.type: artwork.name for artwork in get_song_artwork(song)
    }


@event.listens_for(Session, "before_flush")
def update_song_metadata(session, flush_context, instances):
    song_to_refresh = []
    songs_changed = False

    for obj in session.new | session.dirty | session.deleted:
        if isinstance(obj, Song):
            songs_changed = True
            if obj not in session.deleted:
                song_to_refresh.append(obj)

    if songs_changed:
        session.info["search_cache_dirty"] = True
        invalidate_search_cache()

    for song in song_to_refresh:
        refresh_song_metadata(song)


@event.listens_for(Session, "after_commit")
def invalidate_search_cache_after_commit(session):
    if session.info.pop("search_cache_dirty", False):
        invalidate_search_cache()


@event.listens_for(Session, "after_rollback")
def clear_search_cache_flag_after_rollback(session):
    session.info.pop("search_cache_dirty", None)
