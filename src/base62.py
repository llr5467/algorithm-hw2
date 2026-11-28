"""Encode and decode non-negative integers using the base62 alphabet."""

DIGITS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_VALUES = {character: value for value, character in enumerate(DIGITS)}


def encode(n: int) -> str:
    """Return the base62 representation of a non-negative integer."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0:
        return DIGITS[0]

    encoded = []
    while n:
        n, remainder = divmod(n, len(DIGITS))
        encoded.append(DIGITS[remainder])
    return "".join(reversed(encoded))


def decode(s: str) -> int:
    """Return the non-negative integer represented by a base62 string."""
    if not isinstance(s, str):
        raise TypeError("s must be a string")
    if not s:
        raise ValueError("s must not be empty")

    value = 0
    for character in s:
        try:
            digit = _VALUES[character]
        except KeyError:
            raise ValueError(f"invalid base62 character: {character!r}") from None
        value = value * len(DIGITS) + digit
    return value
