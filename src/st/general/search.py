from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from st.features.song import Song


@dataclass
class SearchObject:
    id: Any
    value: str
    bias: float = 0


def normalise(text: str):
    text = text.lower()
    for c in ",.'();":
        text = text.replace(c, "")

    return text.replace("_", " ")


def get_distance(value: str, query: str):
    m = len(query)
    n = len(value)

    table = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(1, m + 1):
        table[i][0] = i

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if query[i - 1] == value[j - 1] else 1

            table[i][j] = min(
                table[i - 1][j] + 1,  # delete
                table[i][j - 1] + 1,  # insert
                table[i - 1][j - 1] + cost,  # match/substitute
            )

    return min(table[m])


def search(objects: list[SearchObject], query: str) -> list[SearchObject]:
    query = normalise(query)
    if len(query) == 0:
        return objects

    results: list[tuple[float, SearchObject]] = []
    for obj in objects:
        dist = get_distance(obj.value, query)
        sizediff = abs(len(query) - len(obj.value))

        total = dist * 1 + sizediff * 0.08 - obj.bias
        results.append((total, obj))

    results.sort(key=lambda x: x[0])

    seen: set[Any] = set()
    output: list[SearchObject] = []

    for total, obj in results:
        if obj.id not in seen:
            seen.add(obj.id)
            output.append(obj)

    return output


def song_search_objects(
    songs: list[Song],
) -> list[SearchObject]:
    objects = []

    now = datetime.now(UTC)
    for song in songs:
        date_bias = (song.date_released - now).days * 0.001

        objects.append(SearchObject(song.id, normalise(song.title), date_bias))
        for artist in song.artists:
            objects.append(
                SearchObject(
                    song.id, normalise(artist.name), bias=date_bias - 0.5
                )
            )

    return objects
