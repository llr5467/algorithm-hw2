"""In-memory URL shortener backed by linear probing."""

from src.linear_hash_table import LinearProbingHashTable
from src.shortener import URLShortener

_linear_shortener = URLShortener(LinearProbingHashTable)


def shorten(url: str) -> str:
    """Shorten a URL using linear probing."""
    return _linear_shortener.shorten(url)


def expand(code: str) -> str:
    """Expand a linear-probing short code."""
    return _linear_shortener.expand(code)


def table_snapshot() -> tuple[tuple[tuple[str, str], ...], ...]:
    """Return URL-to-code entries arranged by linear-probing slot."""
    return _linear_shortener.table_snapshot()


def url_hash_trace(url: str) -> tuple[tuple[str, int, int, int], ...]:
    """Return the Horner hash steps for a URL key."""
    return _linear_shortener.url_hash_trace(url)


def url_probe_trace(url: str) -> tuple[int, ...]:
    """Return the slot indices inspected while locating a URL key."""
    return _linear_shortener.url_probe_trace(url)
