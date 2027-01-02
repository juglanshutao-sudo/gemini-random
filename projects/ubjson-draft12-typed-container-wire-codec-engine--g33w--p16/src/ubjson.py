from decimal import Decimal, InvalidOperation
import struct
from typing import Any, Tuple


class UBJSONError(ValueError):
    pass


def _encode_int(v: int) -> bytes:
    if -128 <= v <= 127:
        return b"i" + struct.pack(">b", v)
    if 0 <= v <= 255:
        return b"U" + struct.pack(">B", v)
    if -32768 <= v <= 32767:
        return b"I" + struct.pack(">h", v)
    if -2147483648 <= v <= 2147483647:
        return b"l" + struct.pack(">i", v)
    if -9223372036854775808 <= v <= 9223372036854775807:
        return b"L" + struct.pack(">q", v)
    s = str(v).encode("ascii")
    return b"H" + _encode_int(len(s)) + s


def encode(obj: Any) -> bytes:
    if obj is None:
        return b"Z"
    if isinstance(obj, bool):
        return b"T" if obj else b"F"
    if isinstance(obj, int):
        return _encode_int(obj)
    if isinstance(obj, float):
        return b"D" + struct.pack(">d", obj)
    if isinstance(obj, Decimal):
        s = str(obj).encode("ascii")
        return b"H" + _encode_int(len(s)) + s
    if isinstance(obj, str):
        b = obj.encode("utf-8")
        return b"S" + _encode_int(len(b)) + b
    if isinstance(obj, (bytes, bytearray)):
        return b"[$U#" + _encode_int(len(obj)) + bytes(obj)
    if isinstance(obj, list):
        if obj and all(type(x) is int and 0 <= x <= 255 for x in obj):
            return b"[$U#" + _encode_int(len(obj)) + bytes(obj)
        return b"[" + b"".join(encode(x) for x in obj) + b"]"
    if isinstance(obj, dict):
        parts = [b"{"]
        for k, v in obj.items():
            if not isinstance(k, str):
                raise UBJSONError("Object keys must be strings.")
            kb = k.encode("utf-8")
            parts.append(_encode_int(len(kb)) + kb + encode(v))
        parts.append(b"}")
        return b"".join(parts)
    raise UBJSONError(f"Unsupported type: {type(obj).__name__}")


def _read_bytes(buf: bytes, pos: int, n: int) -> Tuple[bytes, int]:
    if n < 0 or pos + n > len(buf):
        raise UBJSONError("Unexpected end of UBJSON payload.")
    return buf[pos : pos + n], pos + n


def _read_marker(buf: bytes, pos: int) -> Tuple[str, int]:
    while pos < len(buf) and chr(buf[pos]) == "N":
        pos += 1
    if pos >= len(buf):
        raise UBJSONError("Unexpected EOF while reading marker.")
    return chr(buf[pos]), pos + 1


def _decode_typed(buf: bytes, pos: int, marker: str) -> Tuple[Any, int]:
    if marker == "Z":
        return None, pos
    if marker == "T":
        return True, pos
    if marker == "F":
        return False, pos
    if marker == "i":
        raw, pos = _read_bytes(buf, pos, 1)
        return struct.unpack(">b", raw)[0], pos
    if marker == "U":
        raw, pos = _read_bytes(buf, pos, 1)
        return struct.unpack(">B", raw)[0], pos
    if marker == "I":
        raw, pos = _read_bytes(buf, pos, 2)
        return struct.unpack(">h", raw)[0], pos
    if marker == "l":
        raw, pos = _read_bytes(buf, pos, 4)
        return struct.unpack(">i", raw)[0], pos
    if marker == "L":
        raw, pos = _read_bytes(buf, pos, 8)
        return struct.unpack(">q", raw)[0], pos
    if marker == "d":
        raw, pos = _read_bytes(buf, pos, 4)
        return struct.unpack(">f", raw)[0], pos
    if marker == "D":
        raw, pos = _read_bytes(buf, pos, 8)
        return struct.unpack(">d", raw)[0], pos
    if marker == "C":
        raw, pos = _read_bytes(buf, pos, 1)
        try:
            return raw.decode("ascii"), pos
        except UnicodeDecodeError as exc:
            raise UBJSONError("Invalid ASCII char marker.") from exc
    if marker == "S":
        ln, pos = _decode_at(buf, pos)
        if not isinstance(ln, int) or ln < 0:
            raise UBJSONError("Invalid string length.")
        raw, pos = _read_bytes(buf, pos, ln)
        try:
            return raw.decode("utf-8"), pos
        except UnicodeDecodeError as exc:
            raise UBJSONError("Invalid UTF-8 string.") from exc
    if marker == "H":
        ln, pos = _decode_at(buf, pos)
        if not isinstance(ln, int) or ln < 0:
            raise UBJSONError("Invalid high-precision number length.")
        raw_b, pos = _read_bytes(buf, pos, ln)
        try:
            raw = raw_b.decode("ascii")
            dec = Decimal(raw)
        except (UnicodeDecodeError, InvalidOperation) as exc:
            raise UBJSONError(f"Malformed high-precision number: {raw_b!r}") from exc
        if dec == dec.to_integral_value() and "." not in raw and "e" not in raw.lower():
            return int(dec), pos
        return dec, pos
    if marker == "[":
        return _decode_array(buf, pos)
    if marker == "{":
        return _decode_object(buf, pos)
    raise UBJSONError(f"Unknown UBJSON marker: {marker!r}")


def _decode_array(buf: bytes, pos: int) -> Tuple[Any, int]:
    if pos >= len(buf):
        raise UBJSONError("Truncated array.")
    m = chr(buf[pos])
    if m == "$":
        if pos + 2 >= len(buf):
            raise UBJSONError("Truncated typed array header.")
        t_marker = chr(buf[pos + 1])
        pos += 2
        if chr(buf[pos]) != "#":
            raise UBJSONError("Typed container requires '#' count.")
        count, pos = _decode_at(buf, pos + 1)
        if not isinstance(count, int) or count < 0:
            raise UBJSONError("Invalid array count.")
        if t_marker == "U":
            raw, pos = _read_bytes(buf, pos, count)
            return raw, pos
        items = []
        for _ in range(count):
            val, pos = _decode_typed(buf, pos, t_marker)
            items.append(val)
        return items, pos
    if m == "#":
        count, pos = _decode_at(buf, pos + 1)
        if not isinstance(count, int) or count < 0:
            raise UBJSONError("Invalid array count.")
        items = []
        for _ in range(count):
            val, pos = _decode_at(buf, pos)
            items.append(val)
        return items, pos
    items = []
    while True:
        while pos < len(buf) and chr(buf[pos]) == "N":
            pos += 1
        if pos >= len(buf):
            raise UBJSONError("Unterminated array.")
        if chr(buf[pos]) == "]":
            return items, pos + 1
        val, pos = _decode_at(buf, pos)
        items.append(val)


def _decode_key(buf: bytes, pos: int) -> Tuple[str, int]:
    ln, pos = _decode_at(buf, pos)
    if not isinstance(ln, int) or ln < 0:
        raise UBJSONError("Invalid object key length.")
    raw, pos = _read_bytes(buf, pos, ln)
    try:
        return raw.decode("utf-8"), pos
    except UnicodeDecodeError as exc:
        raise UBJSONError("Invalid UTF-8 object key.") from exc


def _decode_object(buf: bytes, pos: int) -> Tuple[dict, int]:
    if pos >= len(buf):
        raise UBJSONError("Truncated object.")
    m = chr(buf[pos])
    if m == "$":
        if pos + 2 >= len(buf):
            raise UBJSONError("Truncated typed object header.")
        t_marker = chr(buf[pos + 1])
        pos += 2
        if chr(buf[pos]) != "#":
            raise UBJSONError("Typed object requires '#' count.")
        count, pos = _decode_at(buf, pos + 1)
        if not isinstance(count, int) or count < 0:
            raise UBJSONError("Invalid object count.")
        out = {}
        for _ in range(count):
            k, pos = _decode_key(buf, pos)
            val, pos = _decode_typed(buf, pos, t_marker)
            out[k] = val
        return out, pos
    if m == "#":
        count, pos = _decode_at(buf, pos + 1)
        if not isinstance(count, int) or count < 0:
            raise UBJSONError("Invalid object count.")
        out = {}
        for _ in range(count):
            k, pos = _decode_key(buf, pos)
            val, pos = _decode_at(buf, pos)
            out[k] = val
        return out, pos
    out = {}
    while True:
        while pos < len(buf) and chr(buf[pos]) == "N":
            pos += 1
        if pos >= len(buf):
            raise UBJSONError("Unterminated object.")
        if chr(buf[pos]) == "}":
            return out, pos + 1
        k, pos = _decode_key(buf, pos)
        val, pos = _decode_at(buf, pos)
        out[k] = val


def _decode_at(buf: bytes, pos: int) -> Tuple[Any, int]:
    marker, pos = _read_marker(buf, pos)
    return _decode_typed(buf, pos, marker)


def decode(buf: bytes) -> Any:
    if not isinstance(buf, (bytes, bytearray)):
        raise UBJSONError("Input must be bytes.")
    val, pos = _decode_at(bytes(buf), 0)
    while pos < len(buf) and chr(buf[pos]) == "N":
        pos += 1
    if pos != len(buf):
        raise UBJSONError(f"Trailing bytes at offset {pos}")
    return val
