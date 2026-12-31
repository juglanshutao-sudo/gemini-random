"""Zero-dependency UBJSON Draft-12 binary wire codec with optimized typed containers ($T#N)."""
from __future__ import annotations
import struct
from typing import Any, Tuple


class UBJSONError(ValueError):
    pass


def _encode_int(v: int) -> bytes:
    if 0 <= v <= 255:
        return b"U" + struct.pack(">B", v)
    if -128 <= v <= 127:
        return b"i" + struct.pack(">b", v)
    if -32768 <= v <= 32767:
        return b"I" + struct.pack(">h", v)
    if -2147483648 <= v <= 2147483647:
        return b"l" + struct.pack(">i", v)
    if -(1 << 63) <= v <= (1 << 63) - 1:
        return b"L" + struct.pack(">q", v)
    s = str(v).encode("ascii")
    return b"H" + _encode_int(len(s)) + s


def encode(obj: Any, optimize_arrays: bool = True) -> bytes:
    if obj is None:
        return b"Z"
    if isinstance(obj, bool):
        return b"T" if obj else b"F"
    if isinstance(obj, int):
        return _encode_int(obj)
    if isinstance(obj, float):
        return b"D" + struct.pack(">d", obj)
    if isinstance(obj, (bytes, bytearray)):
        return b"[$U#" + _encode_int(len(obj)) + bytes(obj)
    if isinstance(obj, str):
        b = obj.encode("utf-8")
        return b"S" + _encode_int(len(b)) + b
    if isinstance(obj, list):
        if optimize_arrays and len(obj) >= 4:
            if all(type(x) is int and -2147483648 <= x <= 2147483647 for x in obj):
                return b"[$l#" + _encode_int(len(obj)) + struct.pack(f">{len(obj)}i", *obj)
            if all(type(x) is float for x in obj):
                return b"[$D#" + _encode_int(len(obj)) + struct.pack(f">{len(obj)}d", *obj)
        return b"[" + b"".join(encode(x, optimize_arrays) for x in obj) + b"]"
    if isinstance(obj, dict):
        parts = [b"{"]
        for k, v in obj.items():
            if not isinstance(k, str):
                raise UBJSONError("UBJSON object keys must be strings")
            kb = k.encode("utf-8")
            parts.append(_encode_int(len(kb)) + kb + encode(v, optimize_arrays))
        parts.append(b"}")
        return b"".join(parts)
    raise UBJSONError(f"Unsupported type: {type(obj).__name__}")


def _read_value(buf: bytes, pos: int, marker: int) -> Tuple[Any, int]:
    ch = chr(marker)
    if ch == "Z":
        return None, pos
    if ch == "T":
        return True, pos
    if ch == "F":
        return False, pos
    if ch == "i":
        return struct.unpack_from(">b", buf, pos)[0], pos + 1
    if ch == "U":
        return struct.unpack_from(">B", buf, pos)[0], pos + 1
    if ch == "I":
        return struct.unpack_from(">h", buf, pos)[0], pos + 2
    if ch == "l":
        return struct.unpack_from(">i", buf, pos)[0], pos + 4
    if ch == "L":
        return struct.unpack_from(">q", buf, pos)[0], pos + 8
    if ch == "d":
        return struct.unpack_from(">f", buf, pos)[0], pos + 4
    if ch == "D":
        return struct.unpack_from(">d", buf, pos)[0], pos + 8
    if ch == "C":
        return chr(buf[pos]), pos + 1
    if ch in ("S", "H"):
        ln, pos = _decode_at(buf, pos)
        if not isinstance(ln, int) or ln < 0 or pos + ln > len(buf):
            raise UBJSONError("Invalid string/high-precision length")
        raw = buf[pos : pos + ln].decode("utf-8")
        return (int(raw) if ch == "H" and raw.lstrip("-").isdigit() else raw), pos + ln
    if ch == "[":
        return _decode_array(buf, pos)
    if ch == "{":
        return _decode_object(buf, pos)
    raise UBJSONError(f"Unknown UBJSON marker: {ch!r}")


def _decode_array(buf: bytes, pos: int) -> Tuple[Any, int]:
    elem_type = None
    count = None
    if pos < len(buf) and buf[pos] == ord("$"):
        pos += 1
        elem_type = buf[pos]
        pos += 1
    if pos < len(buf) and buf[pos] == ord("#"):
        pos += 1
        count, pos = _decode_at(buf, pos)
        if not isinstance(count, int) or count < 0:
            raise UBJSONError("Invalid container count")
    if elem_type is not None and count is None:
        raise UBJSONError("Typed container ($) requires count (#)")
    if elem_type == ord("U") and count is not None:
        if pos + count > len(buf):
            raise UBJSONError("Truncated uint8 byte array")
        return bytes(buf[pos : pos + count]), pos + count
    out = []
    if count is not None:
        for _ in range(count):
            if elem_type is not None:
                val, pos = _read_value(buf, pos, elem_type)
            else:
                val, pos = _decode_at(buf, pos)
            out.append(val)
        return out, pos
    while pos < len(buf) and buf[pos] != ord("]"):
        if buf[pos] == ord("N"):
            pos += 1
            continue
        val, pos = _decode_at(buf, pos)
        out.append(val)
    if pos >= len(buf) or buf[pos] != ord("]"):
        raise UBJSONError("Unterminated array")
    return out, pos + 1


def _decode_object(buf: bytes, pos: int) -> Tuple[dict, int]:
    out = {}
    while pos < len(buf) and buf[pos] != ord("}"):
        if buf[pos] == ord("N"):
            pos += 1
            continue
        klen, pos = _decode_at(buf, pos)
        if not isinstance(klen, int) or klen < 0 or pos + klen > len(buf):
            raise UBJSONError("Invalid object key length")
        key = buf[pos : pos + klen].decode("utf-8")
        pos += klen
        val, pos = _decode_at(buf, pos)
        out[key] = val
    if pos >= len(buf) or buf[pos] != ord("}"):
        raise UBJSONError("Unterminated object")
    return out, pos + 1


def _decode_at(buf: bytes, pos: int) -> Tuple[Any, int]:
    if pos >= len(buf):
        raise UBJSONError("Unexpected EOF")
    return _read_value(buf, pos + 1, buf[pos])


def decode(buf: bytes) -> Any:
    val, pos = _decode_at(buf, 0)
    if pos != len(buf):
        raise UBJSONError(f"Trailing bytes after UBJSON payload: {len(buf) - pos}")
    return val
