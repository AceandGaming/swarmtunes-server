from datetime import timedelta
from threading import RLock
from typing import Any

from cachetools import TTLCache

from st.core.config import get_config

SEARCH_CACHE_TTL = timedelta(minutes=get_config().search_cache_ttl_minutes)

search_cache: TTLCache[str, list[Any]] = TTLCache(
    maxsize=100, ttl=SEARCH_CACHE_TTL.total_seconds()
)
search_cache_lock = RLock()


def invalidate_search_cache() -> None:
    with search_cache_lock:
        search_cache.clear()
