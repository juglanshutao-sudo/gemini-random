"""ULID (Universally Unique Lexicographically Sortable Identifier) & Crockford Base32 128-bit codec."""
from __future__ import annotations

import os
import time
import uuid

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
DECODE_MAP: dict[str, int] = {ch: idx for idx, ch in enumerate(ALPHABET)}
# Crockford Base32 case-insensitive aliases
for _ch, _idx in list(DECODE_MAP.items()):
    DECODE_MAP[_ch.lower()] = _idx
for _alias, _val in (("I", 1), ("i", 1), ("L", 1), ("l", 1), ("O", 0), ("o", 0)):
    DECODE_MAP[_alias] = _val

MAX_TIMESTAMP_MS = (1 << 48) - 1
MAX_RANDOMNESS = (1 << 80) - 1


def _encode_base32(value: int, length: int) -> str:
    chars = ["0"] * length
    for i in range(length - 1, -1, -1):
        chars[i] = ALPHABET[value & 31]
        value >>= 5
    return "".join(chars)


def _decode_base32(text: str) -> int:
    val = 0
    for ch in text:
        if ch not in DECODE_MAP:
            raise ValueError(f"invalid Crockford Base32 character: {ch!r}")
        val = (val << 5) | DECODE_MAP[ch]
    return val


def encode_ulid(timestamp_ms: int, randomness: int) -> str:
    """Encode 48-bit millisecond timestamp + 80-bit randomness into canonical 26-char ULID."""
    if isinstance(timestamp_ms, bool) or not isinstance(timestamp_ms, int):
        raise TypeError("timestamp_ms must be an int")
    if isinstance(randomness, bool) or not isinstance(randomness, int):
        raise TypeError("randomness must be an int")
    if not (0 <= timestamp_ms <= MAX_TIMESTAMP_MS):
        raise ValueError("timestamp_ms out of 48-bit range")
    if not (0 <= randomness <= MAX_RANDOMNESS):
        raise ValueError("randomness out of 80-bit range")
    return _encode_base32(timestamp_ms, 10) + _encode_base32(randomness, 16)


def decode_ulid(ulid_str: str) -> tuple[int, int]:
    """Decode canonical or Crockford-aliased 26-char ULID to (timestamp_ms, randomness)."""
    if not isinstance(ulid_str, str):
        raise TypeError("ulid_str must be a str")
    clean = ulid_str.replace("-", "")
    if len(clean) != 26:
        raise ValueError(f"ULID must be 26 characters (got {len(clean)})")
    # First character cannot exceed '7' (top 2 bits of 50-bit timestamp encoding must be 0)
    first_val = DECODE_MAP.get(clean[0])
    if first_val is None:
        raise ValueError(f"invalid Crockford Base32 character: {clean[0]!r}")
    if first_val > 7:
        raise ValueError("ULID overflow: first character must be <= '7'")
    ts = _decode_base32(clean[:10])
    rnd = _decode_base32(clean[10:])
    return ts, rnd


def ulid_to_bytes(ulid_str: str) -> bytes:
    ts, rnd = decode_ulid(ulid_str)
    return ((ts << 80) | rnd).to_bytes(16, "big")


def bytes_to_ulid(raw: bytes) -> str:
    if not isinstance(raw, (bytes, bytearray)) or len(raw) != 16:
        raise ValueError("raw must be exactly 16 bytes")
    val = int.from_bytes(raw, "big")
    return encode_ulid(val >> 80, val & MAX_RANDOMNESS)


def ulid_to_uuid(ulid_str: str) -> uuid.UUID:
    return uuid.UUID(bytes=ulid_to_bytes(ulid_str))


def uuid_to_ulid(u: uuid.UUID) -> str:
    if not isinstance(u, uuid.UUID):
        raise TypeError("u must be a uuid.UUID")
    return bytes_to_ulid(u.bytes)


class MonotonicULIDGenerator:
    """Thread-local monotonic ULID generator guaranteeing strict lexicographical ordering within the same ms."""

    def __init__(self) -> None:
        self._last_ts = -1
        self._last_rnd = 0

    def generate(self, timestamp_ms: int | None = None) -> str:
        ts = int(time.time() * 1000) if timestamp_ms is None else timestamp_ms
        if isinstance(ts, bool) or not isinstance(ts, int) or not (0 <= ts <= MAX_TIMESTAMP_MS):
            raise ValueError("timestamp_ms out of 48-bit range")
        if ts == self._last_ts:
            if self._last_rnd >= MAX_RANDOMNESS:
                raise OverflowError("monotonic 80-bit randomness overflow within same millisecond")
            self._last_rnd += 1
        else:
            self._last_ts = ts
            self._last_rnd = int.from_bytes(os.urandom(10), "big")
        return encode_ulid(self._last_ts, self._last_rnd)
