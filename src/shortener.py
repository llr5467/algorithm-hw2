"""In-memory URL shortening backed by custom hash tables."""

from collections.abc import Callable
from typing import Protocol
from urllib.parse import urlsplit

from src.base62 import encode
from src.hash_table import HashTable


class _StringTable(Protocol):
    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str) -> None: ...

    def items_by_bucket(self) -> tuple[tuple[tuple[str, str], ...], ...]: ...

    def hash_trace(self, key: str) -> tuple[tuple[str, int, int, int], ...]: ...


class URLShortener:
    """URL mapping service backed by a supplied custom hash table."""

    def __init__(self, table_factory: Callable[[], _StringTable] = HashTable) -> None:
        self._url_to_code = table_factory()
        self._code_to_url = table_factory()
        self._next_id = 0

    def shorten(self, url: str) -> str:
        _validate_url(url)
        existing_code = self._url_to_code.get(url)
        if existing_code is not None:
            return existing_code

        code = encode(self._next_id)
        self._next_id += 1
        self._url_to_code.set(url, code)
        self._code_to_url.set(code, url)
        return code

    def expand(self, code: str) -> str:
        if not isinstance(code, str):
            raise TypeError("code must be a string")

        url = self._code_to_url.get(code)
        if url is None:
            raise KeyError(code)
        return url

    def table_snapshot(self) -> tuple[tuple[tuple[str, str], ...], ...]:
        return self._url_to_code.items_by_bucket()

    def url_hash_trace(self, url: str) -> tuple[tuple[str, int, int, int], ...]:
        return self._url_to_code.hash_trace(url)

    def url_probe_trace(self, url: str) -> tuple[int, ...]:
        probe_trace = getattr(self._url_to_code, "probe_trace", None)
        if probe_trace is None:
            return ()
        return probe_trace(url)


def _validate_url(url: str) -> None:
    if not isinstance(url, str):
        raise TypeError("url must be a string")
    if any(ord(character) < 32 or ord(character) == 127 for character in url):
        raise ValueError("URL must not contain control characters")

    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as error:
        raise ValueError(f"invalid URL: {url!r}") from error

    if (
        parsed.scheme.lower() not in ("http", "https")
        or not hostname
        or (port is not None and not 0 <= port <= 65535)
    ):
        raise ValueError(f"invalid URL: {url!r}")


_default_shortener = URLShortener()


def shorten(url: str) -> str:
    """Shorten a URL using separate chaining."""
    return _default_shortener.shorten(url)


def expand(code: str) -> str:
    """Expand a separate-chaining short code."""
    return _default_shortener.expand(code)


def table_snapshot() -> tuple[tuple[tuple[str, str], ...], ...]:
    """Return URL-to-code chains for rendering the current table."""
    return _default_shortener.table_snapshot()


def url_hash_trace(url: str) -> tuple[tuple[str, int, int, int], ...]:
    """Return the table's Horner hash steps for a URL key."""
    return _default_shortener.url_hash_trace(url)
