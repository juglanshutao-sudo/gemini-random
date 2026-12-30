"""Sans-I/O Streaming RESP3 Redis Wire Protocol Codec (V2: CRLF-safe, DoS-bounded, strict RESP3Error)."""
import math
from dataclasses import dataclass
from typing import Any, List, Tuple


class RESP3Error(ValueError):
    pass


@dataclass(frozen=True)
class SimpleError:
    message: str


@dataclass(frozen=True)
class BulkError:
    message: str


@dataclass(frozen=True)
class VerbatimString:
    encoding: str
    data: str


@dataclass(frozen=True)
class PushFrame:
    elements: List[Any]


@dataclass(frozen=True)
class AttributedValue:
    attributes: dict
    value: Any


def encode(obj: Any) -> bytes:
    if obj is None:
        return b"_\r\n"
    if isinstance(obj, bool):
        return b"#t\r\n" if obj else b"#f\r\n"
    if isinstance(obj, int):
        if -9223372036854775808 <= obj <= 9223372036854775807:
            return f":{obj}\r\n".encode("ascii")
        return f"({obj}\r\n".encode("ascii")
    if isinstance(obj, float):
        if math.isnan(obj):
            return b",nan\r\n"
        if math.isinf(obj):
            return b",inf\r\n" if obj > 0 else b",-inf\r\n"
        return f",{obj!r}\r\n".encode("ascii")
    if isinstance(obj, bytes):
        return f"${len(obj)}\r\n".encode("ascii") + obj + b"\r\n"
    if isinstance(obj, str):
        b = obj.encode("utf-8")
        return f"${len(b)}\r\n".encode("ascii") + b + b"\r\n"
    if isinstance(obj, SimpleError):
        if "\r" in obj.message or "\n" in obj.message:
            raise RESP3Error("SimpleError message must not contain CR or LF")
        return f"-{obj.message}\r\n".encode("utf-8")
    if isinstance(obj, BulkError):
        b = obj.message.encode("utf-8")
        return f"!{len(b)}\r\n".encode("ascii") + b + b"\r\n"
    if isinstance(obj, VerbatimString):
        if len(obj.encoding) != 3 or any(c in obj.encoding for c in (":", "\r", "\n")) or not obj.encoding.isascii():
            raise RESP3Error("VerbatimString encoding must be 3 ASCII chars without ':', CR, LF")
        raw = f"{obj.encoding}:{obj.data}".encode("utf-8")
        return f"={len(raw)}\r\n".encode("ascii") + raw + b"\r\n"
    if isinstance(obj, PushFrame):
        return f">{len(obj.elements)}\r\n".encode("ascii") + b"".join(encode(x) for x in obj.elements)
    if isinstance(obj, AttributedValue):
        attr_hdr = f"|{len(obj.attributes)}\r\n".encode("ascii")
        attr_body = b"".join(encode(k) + encode(v) for k, v in obj.attributes.items())
        return attr_hdr + attr_body + encode(obj.value)
    if isinstance(obj, (list, tuple)):
        return f"*{len(obj)}\r\n".encode("ascii") + b"".join(encode(x) for x in obj)
    if isinstance(obj, set):
        items = sorted(obj, key=lambda x: repr(x))
        return f"~{len(items)}\r\n".encode("ascii") + b"".join(encode(x) for x in items)
    if isinstance(obj, dict):
        return f"%{len(obj)}\r\n".encode("ascii") + b"".join(encode(k) + encode(v) for k, v in obj.items())
    raise RESP3Error(f"Unsupported RESP3 type: {type(obj).__name__}")


class _NeedMore(Exception):
    pass


class RESP3StreamParser:
    def __init__(self, max_buffer_bytes: int = 8 * 1024 * 1024, max_bulk_len: int = 4 * 1024 * 1024, max_aggregate_len: int = 65536, max_depth: int = 64):
        self._buf = bytearray()
        self.max_buffer_bytes = max_buffer_bytes
        self.max_bulk_len = max_bulk_len
        self.max_aggregate_len = max_aggregate_len
        self.max_depth = max_depth

    def feed(self, chunk: bytes):
        if len(self._buf) + len(chunk) > self.max_buffer_bytes:
            raise RESP3Error("Buffer size limit exceeded")
        self._buf.extend(chunk)

    def _read_line(self, pos: int) -> Tuple[bytes, int]:
        idx = self._buf.find(b"\r\n", pos)
        if idx == -1:
            raise _NeedMore()
        return bytes(self._buf[pos:idx]), idx + 2

    def _parse_int(self, line: bytes) -> int:
        try:
            return int(line.decode("ascii"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise RESP3Error(f"Invalid integer: {line!r}") from exc

    def _parse_at(self, pos: int, depth: int = 0) -> Tuple[Any, int]:
        if depth > self.max_depth:
            raise RESP3Error("Maximum nesting depth exceeded")
        if pos >= len(self._buf):
            raise _NeedMore()
        prefix = chr(self._buf[pos])
        line, nxt = self._read_line(pos + 1)

        if prefix == "+":
            return line.decode("utf-8"), nxt
        if prefix == "-":
            return SimpleError(line.decode("utf-8")), nxt
        if prefix in (":", "("):
            return self._parse_int(line), nxt
        if prefix == "_":
            if line != b"":
                raise RESP3Error("Invalid null frame")
            return None, nxt
        if prefix == "#":
            if line == b"t":
                return True, nxt
            if line == b"f":
                return False, nxt
            raise RESP3Error(f"Invalid boolean: {line!r}")
        if prefix == ",":
            try:
                s = line.decode("ascii").lower()
                if s == "inf":
                    return float("inf"), nxt
                if s == "-inf":
                    return float("-inf"), nxt
                if s == "nan":
                    return float("nan"), nxt
                return float(s), nxt
            except (ValueError, UnicodeDecodeError) as exc:
                raise RESP3Error(f"Invalid double: {line!r}") from exc
        if prefix in ("$", "!", "="):
            length = self._parse_int(line)
            if length == -1 and prefix == "$":
                return None, nxt
            if length < 0 or length > self.max_bulk_len:
                raise RESP3Error(f"Invalid bulk length: {length}")
            end = nxt + length
            if end + 2 > len(self._buf):
                raise _NeedMore()
            if self._buf[end : end + 2] != b"\r\n":
                raise RESP3Error("Missing CRLF terminator after bulk payload")
            raw = bytes(self._buf[nxt:end])
            if prefix == "$":
                return raw.decode("utf-8"), end + 2
            if prefix == "!":
                return BulkError(raw.decode("utf-8")), end + 2
            text = raw.decode("utf-8")
            if len(text) < 4 or text[3] != ":":
                raise RESP3Error("Malformed verbatim string")
            return VerbatimString(text[:3], text[4:]), end + 2
        if prefix in ("*", "~", ">"):
            count = self._parse_int(line)
            if count == -1 and prefix == "*":
                return None, nxt
            if count < 0 or count > self.max_aggregate_len:
                raise RESP3Error(f"Invalid aggregate count: {count}")
            items = []
            cur = nxt
            for _ in range(count):
                val, cur = self._parse_at(cur, depth + 1)
                items.append(val)
            if prefix == "*":
                return items, cur
            if prefix == "~":
                try:
                    return set(items), cur
                except TypeError as exc:
                    raise RESP3Error("Unhashable element in RESP3 set") from exc
            return PushFrame(items), cur
        if prefix in ("%", "|"):
            pairs = self._parse_int(line)
            if pairs < 0 or pairs > self.max_aggregate_len:
                raise RESP3Error(f"Invalid map/attribute size: {pairs}")
            d = {}
            cur = nxt
            for _ in range(pairs):
                k, cur = self._parse_at(cur, depth + 1)
                v, cur = self._parse_at(cur, depth + 1)
                try:
                    d[k] = v
                except TypeError as exc:
                    raise RESP3Error("Unhashable key in RESP3 map/attribute") from exc
            if prefix == "%":
                return d, cur
            val, cur = self._parse_at(cur, depth + 1)
            return AttributedValue(d, val), cur
        raise RESP3Error(f"Unknown RESP3 prefix byte: {prefix!r}")

    def read_all(self) -> List[Any]:
        out = []
        while True:
            try:
                val, nxt = self._parse_at(0, 0)
                del self._buf[:nxt]
                out.append(val)
            except _NeedMore:
                break
        return out
