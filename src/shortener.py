"""In-memory URL shortening backed by custom hash tables."""

from urllib.parse import urlsplit

from src.base62 import encode
from src.hash_table import HashTable

_url_to_code = HashTable()
_code_to_url = HashTable()
_next_id = 0


def _validate_url(url: str) -> None:
    if not isinstance(url, str):
        raise TypeError("url must be a string")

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


def shorten(url: str) -> str:
    """Return a stable base62 code for a valid HTTP or HTTPS URL."""
    global _next_id

    _validate_url(url)
    existing_code = _url_to_code.get(url)
    if existing_code is not None:
        return existing_code

    code = encode(_next_id)
    _next_id += 1
    _url_to_code.set(url, code)
    _code_to_url.set(code, url)
    return code


def expand(code: str) -> str:
    """Return the original URL for a code, or raise KeyError if not found."""
    if not isinstance(code, str):
        raise TypeError("code must be a string")

    url = _code_to_url.get(code)
    if url is None:
        raise KeyError(code)
    return url
