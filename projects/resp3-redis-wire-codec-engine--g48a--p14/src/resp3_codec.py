"""Zero-dependency Redis RESP2/RESP3 wire codec (V2): strict ASCII syntax, cumulative DoS budget, safe Set/Map."""
from __future__ import annotations
import math, re
from typing import Any, Tuple

_INT_RE = re.compile(rb"^-?[0-9]+$")
_FLOAT_RE = re.compile(rb"^(?:nan|-?inf|-?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)$")


class SimpleString(str):
    pass


class RespError(Exception):
    pass


def encode_resp3(val: Any) -> bytes:
    if val is None:
        return b"_\r\n"
    if isinstance(val, bool):
        return b"#t\r\n" if val else b"#f\r\n"
    if isinstance(val, int):
        if -(1 << 63) <= val <= (1 << 63) - 1:
            return f":{val}\r\n".encode("ascii")
        return f"({val}\r\n".encode("ascii")
    if isinstance(val, float):
        if math.isnan(val):
            return b",nan\r\n"
        if math.isinf(val):
            return b",inf\r\n" if val > 0 else b",-inf\r\n"
        return f",{val!r}\r\n".encode("ascii")
    if isinstance(val, SimpleString):
        if "\r" in val or "\n" in val:
            raise ValueError("SimpleString cannot contain CR or LF")
        return b"+" + val.encode("utf-8") + b"\r\n"
    if isinstance(val, RespError):
        msg = str(val)
        if "\r" in msg or "\n" in msg:
            raise ValueError("RespError cannot contain CR or LF")
        return b"-" + msg.encode("utf-8") + b"\r\n"
    if isinstance(val, bytes):
        return f"${len(val)}\r\n".encode("ascii") + val + b"\r\n"
    if isinstance(val, str):
        b = val.encode("utf-8")
        return f"${len(b)}\r\n".encode("ascii") + b + b"\r\n"
    if isinstance(val, (list, tuple)):
        return f"*{len(val)}\r\n".encode("ascii") + b"".join(encode_resp3(x) for x in val)
    if isinstance(val, set):
        items = sorted(val, key=repr)
        return f"~{len(items)}\r\n".encode("ascii") + b"".join(encode_resp3(x) for x in items)
    if isinstance(val, dict):
        parts = [f"%{len(val)}\r\n".encode("ascii")]
        for k, v in val.items():
            parts.append(encode_resp3(k))
            parts.append(encode_resp3(v))
        return b"".join(parts)
    raise TypeError(f"Unsupported RESP3 type: {type(val).__name__}")


def _strict_int(line: bytes) -> int:
    if not _INT_RE.match(line):
        raise ValueError(f"Malformed RESP3 integer: {line!r}")
    return int(line.decode("ascii"))


def decode_resp3(buf: bytes, max_depth: int = 32, max_elements: int = 100000) -> Tuple[Any, int]:
    if max_depth < 0 or max_elements < 0:
        raise ValueError("max_depth and max_elements must be non-negative")
    n = len(buf)
    seen = [0]

    def read_line(pos: int) -> Tuple[bytes, int]:
        idx = buf.find(b"\r\n", pos)
        if idx == -1:
            raise ValueError("Incomplete RESP frame (missing CRLF)")
        return buf[pos:idx], idx + 2

    def bump(count: int = 1):
        seen[0] += count
        if seen[0] > max_elements:
            raise ValueError("Cumulative RESP3 element limit exceeded")

    def parse(pos: int, depth: int) -> Tuple[Any, int]:
        if depth > max_depth:
            raise ValueError("Maximum RESP3 nesting depth exceeded")
        if pos >= n:
            raise ValueError("Unexpected EOF in RESP3 stream")
        bump(1)
        prefix = buf[pos:pos + 1]
        line, nxt = read_line(pos + 1)
        if prefix == b"+":
            try:
                return SimpleString(line.decode("utf-8")), nxt
            except UnicodeDecodeError as exc:
                raise ValueError("Invalid UTF-8 in SimpleString") from exc
        if prefix == b"-":
            try:
                return RespError(line.decode("utf-8")), nxt
            except UnicodeDecodeError as exc:
                raise ValueError("Invalid UTF-8 in RespError") from exc
        if prefix in (b":", b"("):
            return _strict_int(line), nxt
        if prefix == b"_":
            if line != b"":
                raise ValueError("Malformed RESP3 null")
            return None, nxt
        if prefix == b"#":
            if line == b"t":
                return True, nxt
            if line == b"f":
                return False, nxt
            raise ValueError("Malformed RESP3 boolean")
        if prefix == b",":
            if not _FLOAT_RE.match(line):
                raise ValueError(f"Malformed RESP3 float: {line!r}")
            return float(line.decode("ascii")), nxt
        if prefix == b"$":
            length = _strict_int(line)
            if length == -1:
                return None, nxt
            if length < -1 or length > 64 * 1024 * 1024:
                raise ValueError("Invalid bulk string length")
            end = nxt + length
            if end + 2 > n or buf[end:end + 2] != b"\r\n":
                raise ValueError("Incomplete or unterminated bulk string")
            return buf[nxt:end], end + 2
        if prefix == b"*":
            cnt = _strict_int(line)
            if cnt == -1:
                return None, nxt
            if cnt < -1 or cnt > max_elements:
                raise ValueError("Array size exceeds limit")
            arr = []
            cur = nxt
            for _ in range(cnt):
                val, cur = parse(cur, depth + 1)
                arr.append(val)
            return arr, cur
        if prefix == b"~":
            cnt = _strict_int(line)
            if cnt < 0 or cnt > max_elements:
                raise ValueError("Set size exceeds limit")
            out = set()
            cur = nxt
            for _ in range(cnt):
                val, cur = parse(cur, depth + 1)
                try:
                    out.add(val)
                except TypeError as exc:
                    raise ValueError(f"Unhashable RESP3 Set element: {type(val).__name__}") from exc
            return out, cur
        if prefix == b"%":
            cnt = _strict_int(line)
            if cnt < 0 or cnt > max_elements:
                raise ValueError("Map size exceeds limit")
            out = {}
            cur = nxt
            for _ in range(cnt):
                k, cur = parse(cur, depth + 1)
                v, cur = parse(cur, depth + 1)
                try:
                    out[k] = v
                except TypeError as exc:
                    raise ValueError(f"Unhashable RESP3 Map key: {type(k).__name__}") from exc
            return out, cur
        raise ValueError(f"Unknown RESP3 prefix byte: {prefix!r}")

    return parse(0, 0)
