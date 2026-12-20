"""Tool to add songs from YT"""

import sys
from dataclasses import asdict
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

import questionary

from st.database.database import create as create_db
from st.database.dependencies import db_session
from st.external.youtube import create_metadata, get_duration, get_video
from st.features.metadata import MetaArtist
from st.features.song import (
    AudioReferenceType,
    SongAudioReference,
    create_song_service,
)


def parse_youtube_id(url: str) -> str | None:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"}:
        return None

    host = (parsed.hostname or "").removeprefix("www.")
    if host in {"youtube.com", "m.youtube.com", "music.youtube.com"}:
        if parsed.path == "/watch":
            ids = parse_qs(parsed.query).get("v")
            return ids[0] if ids else None

        for prefix in ("/shorts/", "/embed/", "/live/"):
            if parsed.path.startswith(prefix):
                video_id = parsed.path[len(prefix) :].split("/", 1)[0]
                return video_id or None

        return None

    if host == "youtu.be":
        video_id = parsed.path.lstrip("/").split("/", 1)[0]
        return video_id or None

    return None


create_db()

while True:
    yt_url = questionary.text("Enter the video url:").ask()
    if yt_url is None:
        sys.exit(0)

    yt_id = parse_youtube_id(yt_url)
    if yt_id is None:
        print("Invalid URL")
        continue

    break

video = get_video(yt_id)
_, metadata = create_metadata(video)

print("Metadata:")
for key, value in asdict(metadata).items():
    print(f"  {key}: {value}")

if questionary.confirm(
    "Would you like to edit the above data?", default=True
).ask():
    metadata.title = questionary.text(
        "Title (English):", default=metadata.title
    ).ask()
    if metadata.title is None:
        sys.exit(0)
    metadata.title_og = (
        questionary.text(
            "Original title:", default=metadata.title_og or ""
        ).ask()
        or None
    )
    metadata.date = datetime.fromisoformat(
        questionary.text(
            "Date (ISO):",
            default=metadata.date.isoformat(),
        ).ask()
    )

    new_artists = []
    i = 0
    while True:
        artist = metadata.artists[i] if i < len(metadata.artists) else None

        name = questionary.text(
            f"Artist Name {i + 1} (English):",
            default=artist.name if artist else "",
        ).ask()
        if name is None:
            sys.exit(0)
        if not name:
            break
        og_name = questionary.text(
            f"Original Artist Name {i + 1}:",
        ).ask()
        if og_name is None:
            sys.exit(0)

        new_artists.append(MetaArtist(name=name, name_og=og_name))
        i += 1

        if (
            i >= len(metadata.artists)
            and not questionary.confirm(
                "Add another artist?", default=False
            ).ask()
        ):
            break

    new_singers = []
    i = 0
    while True:
        singer = metadata.singers[i] if i < len(metadata.singers) else None

        name = questionary.text(
            f"Singer Name {i + 1} (English):",
            default=singer.name if singer else "",
        ).ask()
        if name is None:
            sys.exit(0)
        if not name:
            break
        og_name = questionary.text(
            f"Original Singer Name {i + 1}:",
        ).ask()
        if og_name is None:
            sys.exit(0)

        new_singers.append(MetaArtist(name=name, name_og=og_name))
        i += 1

        if (
            i >= len(metadata.singers)
            and not questionary.confirm(
                "Add another singer?", default=False
            ).ask()
        ):
            break

    metadata.artists = new_artists
    metadata.singers = new_singers

with db_session() as db:
    song_service = create_song_service(db)

    ref = SongAudioReference(
        type=AudioReferenceType.YOUTUBE,
        external_id=yt_id,
    )

    song_service.create_from_metadata(
        metadata,
        [ref],
        get_duration(video).total_seconds(),
    )

print("Done!")
