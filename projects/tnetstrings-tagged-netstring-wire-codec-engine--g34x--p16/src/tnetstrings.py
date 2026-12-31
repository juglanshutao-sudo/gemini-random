"""TNetstrings (Tagged Netstrings) canonical wire codec & strict streaming validator.

Format: <decimal_byte_length>:<payload><type_tag>
Tags:
  ',' = byte string / UTF-8 string
  '#' = integer
  '^' = float
  '!' = boolean ('true' / 'false')
  '~' = null (0:~)
  ']' = list
  '}' = dictionary (alternating string keys & values)
"""
from __future__ import annotations
import math
from typing import Any, Tuple


class TNetstringError(ValueError):
    """Raised on malformed, truncated, or unsafe TNetstring frames."""


def dumps(obj: Any, max_depth: int = 64) -> bytes:
    """Serialize a Python object into canonical TNetstrings wire bytes."""
    if max_depth < 0:
        raise TNetstringError("Maximum nesting depth exceeded during encoding")
    if obj is None:
        return b"0:~"
    if isinstance(obj, bool):
        payload = b"true" if obj else b"false"
        return f"{len(payload)}:".encode("ascii") + payload + b"!"
    if isinstance(obj, int):
        payload = str(obj).encode("ascii")
        return f"{len(payload)}:".encode("ascii") + payload + b"#"
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise TNetstringError("NaN and Infinity are not valid TNetstring floats")
        payload = repr(obj).encode("ascii")
        return f"{len(payload)}:".encode("ascii") + payload + b"^"
    if isinstance(obj, bytes):
        return f"{len(obj)}:".encode("ascii") + obj + b","
    if isinstance(obj, str):
        raw = obj.encode("utf-8")
        return f"{len(raw)}:".encode("ascii") + raw + b","
    if isinstance(obj, (list, tuple)):
        inner = b"".join(dumps(item, max_depth - 1) for item in obj)
        return f"{len(inner)}:".encode("ascii") + inner + b"]"
    if isinstance(obj, dict):
        parts = []
        # Deterministic canonical key order
        for k in sorted(obj.keys()):
            if not isinstance(k, (str, bytes)):
                raise TNetstringError(f"TNetstring dict keys must be str/bytes, got {type(k).__name__}")
            parts.append(dumps(k, max_depth - 1))
            parts.append(dumps(obj[k], max_depth - 1))
        inner = b"".join(parts)
        return f"{len(inner)}:".encode("ascii") + inner + b"}"
    raise TNetstringError(f"Unsupported type: {type(obj).__name__}")


def parse_one(data: bytes, offset: int = 0, max_depth: int = 64, max_payload: int = 16 * 1024 * 1024,
              decode_str: bool = True) -> Tuple[Any, int]:
    """Parse a single TNetstring frame starting at offset. Returns (value, next_offset)."""
    if max_depth < 0:
        raise TNetstringError("Maximum nesting depth exceeded")
    if offset >= len(data):
        raise TNetstringError("Unexpected end of stream")
    colon = data.find(b":", offset, offset + 12)
    if colon == -1:
        raise TNetstringError("Missing length delimiter ':'")
    len_bytes = data[offset:colon]
    if not len_bytes or not len_bytes.isdigit():
        raise TNetstringError(f"Invalid length prefix: {len_bytes!r}")
    if len(len_bytes) > 1 and len_bytes[0:1] == b"0":
        raise TNetstringError("Non-canonical leading zero in length prefix")
    length = int(len_bytes)
    if length > max_payload:
        raise TNetstringError(f"Payload length {length} exceeds max_payload {max_payload}")
    payload_start = colon + 1
    payload_end = payload_start + length
    if payload_end >= len(data):
        raise TNetstringError("Truncated frame: missing payload or type tag")
    payload = data[payload_start:payload_end]
    tag = data[payload_end:payload_end + 1]
    next_off = payload_end + 1

    if tag == b",":
        return (payload.decode("utf-8") if decode_str else payload, next_off)
    if tag == b"#":
        try:
            s = payload.decode("ascii")
            if not s or (s[0] == "-" and len(s) == 1):
                raise ValueError
            return (int(s), next_off)
        except Exception:
            raise TNetstringError(f"Invalid integer payload: {payload!r}")
    if tag == b"^":
        try:
            val = float(payload.decode("ascii"))
            if not math.isfinite(val):
                raise ValueError
            return (val, next_off)
        except Exception:
            raise TNetstringError(f"Invalid float payload: {payload!r}")
    if tag == b"!":
        if payload == b"true":
            return (True, next_off)
        if payload == b"false":
            return (False, next_off)
        raise TNetstringError(f"Invalid boolean payload: {payload!r}")
    if tag == b"~":
        if length != 0:
            raise TNetstringError("Null tag '~' must have zero length")
        return (None, next_off)
    if tag == b"]":
        items = []
        cur = 0
        while cur < len(payload):
            val, cur = parse_one(payload, cur, max_depth - 1, max_payload, decode_str)
            items.append(val)
        return (items, next_off)
    if tag == b"}":
        out = {}
        cur = 0
        while cur < len(payload):
            k, cur = parse_one(payload, cur, max_depth - 1, max_payload, decode_str)
            if not isinstance(k, (str, bytes)):
                raise TNetstringError("Dictionary key must be string/bytes")
            if cur >= len(payload):
                raise TNetstringError("Odd number of elements in dictionary payload")
            v, cur = parse_one(payload, cur, max_depth - 1, max_payload, decode_str)
            out[k] = v
        return (out, next_off)
    raise TNetstringError(f"Unknown type tag: {tag!r}")


def loads(data: bytes, decode_str: bool = True) -> Any:
    val, end = parse_one(data, 0, decode_str=decode_str)
    if end != len(data):
        raise TNetstringError(f"Trailing garbage bytes after frame at offset {end}")
    return val
