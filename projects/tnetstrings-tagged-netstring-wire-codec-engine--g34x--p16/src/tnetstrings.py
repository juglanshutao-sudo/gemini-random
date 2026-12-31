"""TNetstrings (Tagged Netstrings) canonical wire codec & strict streaming validator (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import math
import re
import sys
from typing import Any, Tuple

_INT_RE = re.compile(r"^(?:0|-?[1-9][0-9]*)$")
_FLOAT_RE = re.compile(r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$")


class TNetstringError(ValueError):
    """Raised on malformed, non-canonical, truncated, or unsafe TNetstring frames."""


def dumps(obj: Any, max_depth: int = 64) -> bytes:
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
        key_pairs = []
        for k, v in obj.items():
            if isinstance(k, str):
                kb = k.encode("utf-8")
            elif isinstance(k, bytes):
                kb = k
            else:
                raise TNetstringError(f"TNetstring dict keys must be str/bytes, got {type(k).__name__}")
            key_pairs.append((kb, k, v))
        # Sort canonically by UTF-8 byte value and detect collisions between str & bytes keys
        key_pairs.sort(key=lambda item: item[0])
        for i in range(1, len(key_pairs)):
            if key_pairs[i][0] == key_pairs[i - 1][0]:
                raise TNetstringError("Duplicate canonical key in dictionary")
        parts = []
        for kb, _, v in key_pairs:
            parts.append(f"{len(kb)}:".encode("ascii") + kb + b",")
            parts.append(dumps(v, max_depth - 1))
        inner = b"".join(parts)
        return f"{len(inner)}:".encode("ascii") + inner + b"}"
    raise TNetstringError(f"Unsupported type: {type(obj).__name__}")


def parse_one(data: bytes, offset: int = 0, max_depth: int = 64, max_payload: int = 16 * 1024 * 1024,
              decode_str: bool = True, strict_canonical: bool = True) -> Tuple[Any, int]:
    if max_depth < 0:
        raise TNetstringError("Maximum nesting depth exceeded")
    if offset >= len(data):
        raise TNetstringError("Unexpected end of stream")
    max_digits = len(str(max_payload)) + 1
    colon = data.find(b":", offset, offset + max_digits + 1)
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
        if decode_str:
            try:
                return (payload.decode("utf-8"), next_off)
            except UnicodeDecodeError as exc:
                raise TNetstringError(f"Invalid UTF-8 string payload: {exc}") from exc
        return (payload, next_off)
    if tag == b"#":
        try:
            s = payload.decode("ascii")
        except UnicodeDecodeError as exc:
            raise TNetstringError("Non-ASCII integer payload") from exc
        if not _INT_RE.match(s):
            raise TNetstringError(f"Non-canonical integer payload: {payload!r}")
        return (int(s), next_off)
    if tag == b"^":
        try:
            s = payload.decode("ascii")
        except UnicodeDecodeError as exc:
            raise TNetstringError("Non-ASCII float payload") from exc
        if not _FLOAT_RE.match(s):
            raise TNetstringError(f"Non-canonical float payload: {payload!r}")
        val = float(s)
        if not math.isfinite(val):
            raise TNetstringError(f"Non-finite float payload: {payload!r}")
        return (val, next_off)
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
            val, cur = parse_one(payload, cur, max_depth - 1, max_payload, decode_str, strict_canonical)
            items.append(val)
        return (items, next_off)
    if tag == b"}":
        out = {}
        cur = 0
        prev_key_bytes = None
        while cur < len(payload):
            k, cur = parse_one(payload, cur, max_depth - 1, max_payload, decode_str, strict_canonical)
            if not isinstance(k, (str, bytes)):
                raise TNetstringError("Dictionary key must be string/bytes")
            if k in out:
                raise TNetstringError(f"Duplicate dictionary key: {k!r}")
            kb = k.encode("utf-8") if isinstance(k, str) else k
            if strict_canonical and prev_key_bytes is not None and kb < prev_key_bytes:
                raise TNetstringError("Non-canonical unsorted dictionary keys")
            prev_key_bytes = kb
            if cur >= len(payload):
                raise TNetstringError("Odd number of elements in dictionary payload")
            v, cur = parse_one(payload, cur, max_depth - 1, max_payload, decode_str, strict_canonical)
            out[k] = v
        return (out, next_off)
    raise TNetstringError(f"Unknown type tag: {tag!r}")


def loads(data: bytes, decode_str: bool = True, strict_canonical: bool = True) -> Any:
    val, end = parse_one(data, 0, decode_str=decode_str, strict_canonical=strict_canonical)
    if end != len(data):
        raise TNetstringError(f"Trailing garbage bytes after frame at offset {end}")
    return val


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="TNetstrings Wire Codec CLI")
    ap.add_argument("mode", choices=["encode", "decode"])
    ap.add_argument("payload", help="JSON string (for encode) or TNetstring ASCII (for decode)")
    args = ap.parse_args()
    if args.mode == "encode":
        sys.stdout.buffer.write(dumps(json.loads(args.payload)) + b"\n")
    else:
        print(json.dumps(loads(args.payload.encode("utf-8"))))
