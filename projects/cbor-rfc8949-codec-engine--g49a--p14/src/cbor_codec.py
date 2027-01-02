"""Zero-dependency deterministic RFC 8949 CBOR encoder/decoder (V2: CBORTag, shortest float, dup-key rejection)."""
from __future__ import annotations
from dataclasses import dataclass
import math
import struct
from typing import Any, Dict, Set, Tuple


class CBORError(ValueError):
    pass


@dataclass(frozen=True)
class CBORTag:
    tag: int
    value: Any


def _encode_head(major: int, val: int) -> bytes:
    mt = major << 5
    if val < 24:
        return bytes([mt | val])
    if val < 256:
        return bytes([mt | 24, val])
    if val < 65536:
        return struct.pack(">BH", mt | 25, val)
    if val < 2**32:
        return struct.pack(">BI", mt | 26, val)
    if val < 2**64:
        return struct.pack(">BQ", mt | 27, val)
    raise CBORError(f"Integer out of CBOR 64-bit range: {val}")


def _encode_float_canonical(val: float) -> bytes:
    if math.isnan(val):
        return b"\xf9\x7e\x00"
    try:
        b16 = struct.pack(">e", val)
        if struct.unpack(">e", b16)[0] == val and math.copysign(1.0, struct.unpack(">e", b16)[0]) == math.copysign(1.0, val):
            return b"\xf9" + b16
    except OverflowError:
        pass
    try:
        b32 = struct.pack(">f", val)
        if struct.unpack(">f", b32)[0] == val:
            return b"\xfa" + b32
    except OverflowError:
        pass
    return b"\xfb" + struct.pack(">d", val)


def dumps(obj: Any) -> bytes:
    if obj is None:
        return b"\xf6"
    if obj is False:
        return b"\xf4"
    if obj is True:
        return b"\xf5"
    if isinstance(obj, CBORTag):
        if not isinstance(obj.tag, int) or isinstance(obj.tag, bool) or obj.tag < 0:
            raise CBORError("CBORTag.tag must be non-negative int")
        return _encode_head(6, obj.tag) + dumps(obj.value)
    if isinstance(obj, int):
        if obj >= 0:
            return _encode_head(0, obj)
        return _encode_head(1, -1 - obj)
    if isinstance(obj, float):
        return _encode_float_canonical(obj)
    if isinstance(obj, (bytes, bytearray)):
        b = bytes(obj)
        return _encode_head(2, len(b)) + b
    if isinstance(obj, str):
        b = obj.encode("utf-8")
        return _encode_head(3, len(b)) + b
    if isinstance(obj, (list, tuple)):
        return _encode_head(4, len(obj)) + b"".join(dumps(x) for x in obj)
    if isinstance(obj, dict):
        pairs = sorted(((dumps(k), dumps(v)) for k, v in obj.items()), key=lambda kv: (len(kv[0]), kv[0]))
        return _encode_head(5, len(pairs)) + b"".join(k + v for k, v in pairs)
    raise CBORError(f"Unsupported type: {type(obj).__name__}")


def loads(data: bytes, max_depth: int = 32, max_items: int = 10000, strict_deterministic: bool = False) -> Any:
    if not isinstance(data, (bytes, bytearray)):
        raise CBORError("Input must be bytes")
    buf = bytes(data)
    budget = [max_items]

    def read_uint(ai: int, pos: int) -> Tuple[int, int]:
        if ai < 24:
            return ai, pos
        if ai == 24:
            if pos + 1 > len(buf): raise CBORError("Truncated uint8")
            v = buf[pos]
            if strict_deterministic and v < 24: raise CBORError("Non-canonical uint8")
            return v, pos + 1
        if ai == 25:
            if pos + 2 > len(buf): raise CBORError("Truncated uint16")
            v = struct.unpack_from(">H", buf, pos)[0]
            if strict_deterministic and v < 256: raise CBORError("Non-canonical uint16")
            return v, pos + 2
        if ai == 26:
            if pos + 4 > len(buf): raise CBORError("Truncated uint32")
            v = struct.unpack_from(">I", buf, pos)[0]
            if strict_deterministic and v < 65536: raise CBORError("Non-canonical uint32")
            return v, pos + 4
        if ai == 27:
            if pos + 8 > len(buf): raise CBORError("Truncated uint64")
            v = struct.unpack_from(">Q", buf, pos)[0]
            if strict_deterministic and v < 2**32: raise CBORError("Non-canonical uint64")
            return v, pos + 8
        raise CBORError(f"Unsupported additional info: {ai}")

    def decode(pos: int, depth: int) -> Tuple[Any, int]:
        if depth > max_depth:
            raise CBORError("Maximum nesting depth exceeded")
        budget[0] -= 1
        if budget[0] < 0:
            raise CBORError("Maximum decoded item budget exceeded")
        if pos >= len(buf):
            raise CBORError("Unexpected EOF")
        ib = buf[pos]
        major, ai = ib >> 5, ib & 0x1F
        pos += 1
        if major == 0:
            return read_uint(ai, pos)
        if major == 1:
            v, pos = read_uint(ai, pos)
            return -1 - v, pos
        if major == 2:
            n, pos = read_uint(ai, pos)
            if pos + n > len(buf): raise CBORError("Truncated bytes")
            return buf[pos : pos + n], pos + n
        if major == 3:
            n, pos = read_uint(ai, pos)
            if pos + n > len(buf): raise CBORError("Truncated text")
            try:
                return buf[pos : pos + n].decode("utf-8"), pos + n
            except UnicodeDecodeError as e:
                raise CBORError(f"Invalid UTF-8 in text string: {e}") from e
        if major == 4:
            n, pos = read_uint(ai, pos)
            arr = []
            for _ in range(n):
                item, pos = decode(pos, depth + 1)
                arr.append(item)
            return arr, pos
        if major == 5:
            n, pos = read_uint(ai, pos)
            mp: Dict[Any, Any] = {}
            seen_raw: Set[bytes] = set()
            seen_typed: Set[Tuple[type, Any]] = set()
            prev_raw: bytes = b""
            for _ in range(n):
                k_start = pos
                k, pos = decode(pos, depth + 1)
                k_raw = buf[k_start:pos]
                if k_raw in seen_raw:
                    raise CBORError("Duplicate CBOR map key")
                if strict_deterministic and prev_raw and (len(k_raw), k_raw) < (len(prev_raw), prev_raw):
                    raise CBORError("Non-canonical CBOR map key order")
                seen_raw.add(k_raw)
                prev_raw = k_raw
                try:
                    hash(k)
                except TypeError as e:
                    raise CBORError(f"Unhashable CBOR map key: {type(k).__name__}") from e
                tk = (type(k), k)
                if tk in seen_typed or (k in mp):
                    raise CBORError("Duplicate/colliding CBOR map key")
                seen_typed.add(tk)
                v, pos = decode(pos, depth + 1)
                mp[k] = v
            return mp, pos
        if major == 6:
            tag_num, pos = read_uint(ai, pos)
            inner, pos = decode(pos, depth + 1)
            return CBORTag(tag_num, inner), pos
        if major == 7:
            if ai == 20: return False, pos
            if ai == 21: return True, pos
            if ai == 22: return None, pos
            if ai == 25:
                if pos + 2 > len(buf): raise CBORError("Truncated float16")
                return struct.unpack_from(">e", buf, pos)[0], pos + 2
            if ai == 26:
                if pos + 4 > len(buf): raise CBORError("Truncated float32")
                return struct.unpack_from(">f", buf, pos)[0], pos + 4
            if ai == 27:
                if pos + 8 > len(buf): raise CBORError("Truncated float64")
                return struct.unpack_from(">d", buf, pos)[0], pos + 8
        raise CBORError(f"Unsupported CBOR major={major} ai={ai}")

    val, end = decode(0, 0)
    if end != len(buf):
        raise CBORError("Trailing bytes after CBOR value")
    return val
