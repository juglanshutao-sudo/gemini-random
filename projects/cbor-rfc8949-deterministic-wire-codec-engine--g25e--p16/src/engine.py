"""RFC 8949 CBOR Core Deterministic Wire-Format Binary Codec Engine (V2)."""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


class CBORDecodeError(ValueError):
    """Raised on malformed, truncated, or non-canonical CBOR wire bytes."""


@dataclass(frozen=True)
class CBORTag:
    tag: int
    value: Any


MAX_DECODE_DEPTH = 64


def _encode_head(major: int, val: int) -> bytes:
    if val < 0:
        raise ValueError("CBOR head argument must be non-negative")
    prefix = major << 5
    if val < 24:
        return bytes([prefix | val])
    if val <= 0xFF:
        return struct.pack(">BB", prefix | 24, val)
    if val <= 0xFFFF:
        return struct.pack(">BH", prefix | 25, val)
    if val <= 0xFFFFFFFF:
        return struct.pack(">BI", prefix | 26, val)
    if val <= 0xFFFFFFFFFFFFFFFF:
        return struct.pack(">BQ", prefix | 27, val)
    raise ValueError("Integer exceeds 64-bit CBOR unsigned range")


def _encode_float_deterministic(val: float) -> bytes:
    """RFC 8949 Section 4.2.1 shortest IEEE 754 float encoding (float16 -> float32 -> float64)."""
    if math.isnan(val):
        return b"\xf9\x7e\x00"
    try:
        b16 = struct.pack(">e", val)
        v16 = struct.unpack(">e", b16)[0]
        if v16 == val and math.copysign(1.0, v16) == math.copysign(1.0, val):
            return b"\xf9" + b16
    except OverflowError:
        pass
    try:
        b32 = struct.pack(">f", val)
        v32 = struct.unpack(">f", b32)[0]
        if v32 == val and math.copysign(1.0, v32) == math.copysign(1.0, val):
            return b"\xfa" + b32
    except OverflowError:
        pass
    return b"\xfb" + struct.pack(">d", val)


def dumps(obj: Any, deterministic: bool = True) -> bytes:
    if obj is None:
        return b"\xf6"
    if isinstance(obj, bool):
        return b"\xf5" if obj else b"\xf4"
    if isinstance(obj, int):
        if obj >= 0:
            return _encode_head(0, obj)
        return _encode_head(1, -1 - obj)
    if isinstance(obj, float):
        if deterministic:
            return _encode_float_deterministic(obj)
        return b"\xfb" + struct.pack(">d", obj)
    if isinstance(obj, (bytes, bytearray)):
        raw = bytes(obj)
        return _encode_head(2, len(raw)) + raw
    if isinstance(obj, str):
        raw = obj.encode("utf-8")
        return _encode_head(3, len(raw)) + raw
    if isinstance(obj, (list, tuple)):
        return _encode_head(4, len(obj)) + b"".join(dumps(x, deterministic=deterministic) for x in obj)
    if isinstance(obj, dict):
        encoded_pairs = [
            (dumps(k, deterministic=deterministic), dumps(v, deterministic=deterministic))
            for k, v in obj.items()
        ]
        if deterministic:
            encoded_pairs.sort(key=lambda kv: kv[0])
        return _encode_head(5, len(encoded_pairs)) + b"".join(k + v for k, v in encoded_pairs)
    if isinstance(obj, CBORTag):
        return _encode_head(6, obj.tag) + dumps(obj.value, deterministic=deterministic)
    raise TypeError(f"Unsupported type for CBOR encoding: {type(obj).__name__}")


def _decode_item(buf: memoryview, offset: int, strict_canonical: bool = False, depth: int = 0) -> Tuple[Any, int]:
    if depth > MAX_DECODE_DEPTH:
        raise CBORDecodeError("Maximum CBOR nesting depth exceeded.")
    if offset >= len(buf):
        raise CBORDecodeError("Unexpected end of CBOR input.")
    ib = buf[offset]
    offset += 1
    major = ib >> 5
    ai = ib & 0x1F

    def read_uint(add_info: int, pos: int) -> Tuple[int, int]:
        if add_info < 24:
            return add_info, pos
        sizes = {24: (1, ">B"), 25: (2, ">H"), 26: (4, ">I"), 27: (8, ">Q")}
        if add_info not in sizes:
            raise CBORDecodeError(f"Invalid additional info {add_info}")
        nbytes, fmt = sizes[add_info]
        if pos + nbytes > len(buf):
            raise CBORDecodeError("Truncated integer argument.")
        val = struct.unpack_from(fmt, buf, pos)[0]
        if strict_canonical:
            if (add_info == 24 and val < 24) or (add_info == 25 and val <= 0xFF) or (add_info == 26 and val <= 0xFFFF) or (add_info == 27 and val <= 0xFFFFFFFF):
                raise CBORDecodeError("Non-canonical integer encoding.")
        return val, pos + nbytes

    if major == 0:
        return read_uint(ai, offset)
    if major == 1:
        val, offset = read_uint(ai, offset)
        return -1 - val, offset
    if major == 2:
        if ai == 31:
            if strict_canonical:
                raise CBORDecodeError("Indefinite-length byte string forbidden in deterministic CBOR.")
            chunks = []
            while offset < len(buf) and buf[offset] != 0xFF:
                if (buf[offset] >> 5) != 2 or (buf[offset] & 0x1F) == 31:
                    raise CBORDecodeError("Indefinite byte string chunk must be definite-length bstr.")
                chunk, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
                chunks.append(chunk)
            if offset >= len(buf):
                raise CBORDecodeError("Unterminated indefinite byte string.")
            return b"".join(chunks), offset + 1
        length, offset = read_uint(ai, offset)
        if offset + length > len(buf):
            raise CBORDecodeError("Truncated byte string.")
        return bytes(buf[offset : offset + length]), offset + length
    if major == 3:
        if ai == 31:
            if strict_canonical:
                raise CBORDecodeError("Indefinite-length text string forbidden in deterministic CBOR.")
            parts = []
            while offset < len(buf) and buf[offset] != 0xFF:
                if (buf[offset] >> 5) != 3 or (buf[offset] & 0x1F) == 31:
                    raise CBORDecodeError("Indefinite text string chunk must be definite-length tstr.")
                part, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
                parts.append(part)
            if offset >= len(buf):
                raise CBORDecodeError("Unterminated indefinite text string.")
            return "".join(parts), offset + 1
        length, offset = read_uint(ai, offset)
        if offset + length > len(buf):
            raise CBORDecodeError("Truncated text string.")
        try:
            text = bytes(buf[offset : offset + length]).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise CBORDecodeError("Invalid UTF-8 in text string.") from exc
        return text, offset + length
    if major == 4:
        arr: List[Any] = []
        if ai == 31:
            if strict_canonical:
                raise CBORDecodeError("Indefinite-length array forbidden in deterministic CBOR.")
            while offset < len(buf) and buf[offset] != 0xFF:
                item, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
                arr.append(item)
            if offset >= len(buf):
                raise CBORDecodeError("Unterminated indefinite array.")
            return arr, offset + 1
        length, offset = read_uint(ai, offset)
        for _ in range(length):
            item, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
            arr.append(item)
        return arr, offset
    if major == 5:
        out: Dict[Any, Any] = {}
        seen_wire_keys = set()
        if ai == 31:
            if strict_canonical:
                raise CBORDecodeError("Indefinite-length map forbidden in deterministic CBOR.")
            while offset < len(buf) and buf[offset] != 0xFF:
                k_start = offset
                k, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
                k_bytes = bytes(buf[k_start:offset])
                if k_bytes in seen_wire_keys:
                    raise CBORDecodeError("Duplicate key in indefinite-length map.")
                seen_wire_keys.add(k_bytes)
                v, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
                try:
                    out[k] = v
                except TypeError as exc:
                    raise CBORDecodeError("Unhashable CBOR map key.") from exc
            if offset >= len(buf):
                raise CBORDecodeError("Unterminated indefinite map.")
            return out, offset + 1
        length, offset = read_uint(ai, offset)
        prev_key_bytes: bytes | None = None
        for _ in range(length):
            k_start = offset
            k, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
            k_bytes = bytes(buf[k_start:offset])
            if strict_canonical and prev_key_bytes is not None and k_bytes <= prev_key_bytes:
                raise CBORDecodeError("Map keys are not strictly ordered or contain duplicates.")
            if k_bytes in seen_wire_keys:
                raise CBORDecodeError("Duplicate map key.")
            seen_wire_keys.add(k_bytes)
            prev_key_bytes = k_bytes
            v, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
            try:
                out[k] = v
            except TypeError as exc:
                raise CBORDecodeError("Unhashable CBOR map key.") from exc
        return out, offset
    if major == 6:
        tag_num, offset = read_uint(ai, offset)
        val, offset = _decode_item(buf, offset, strict_canonical, depth + 1)
        return CBORTag(tag_num, val), offset
    if major == 7:
        if ai == 20:
            return False, offset
        if ai == 21:
            return True, offset
        if ai == 22:
            return None, offset
        if ai == 23:
            if strict_canonical:
                raise CBORDecodeError("Simple value undefined (23) rejected in strict canonical mode.")
            return None, offset
        if ai in (25, 26, 27):
            width, fmt = {25: (2, ">e"), 26: (4, ">f"), 27: (8, ">d")}[ai]
            if offset + width > len(buf):
                raise CBORDecodeError(f"Truncated float (ai={ai}).")
            raw_wire = bytes(buf[offset - 1 : offset + width])
            val = struct.unpack_from(fmt, buf, offset)[0]
            if strict_canonical and raw_wire != _encode_float_deterministic(val):
                raise CBORDecodeError("Non-canonical IEEE 754 float or NaN encoding.")
            return val, offset + width
        raise CBORDecodeError(f"Unsupported simple/float additional info {ai}")
    raise CBORDecodeError(f"Unknown major type {major}")


def loads(data: bytes, strict_canonical: bool = False) -> Any:
    mv = memoryview(data)
    val, offset = _decode_item(mv, 0, strict_canonical=strict_canonical, depth=0)
    if offset != len(mv):
        raise CBORDecodeError(f"Trailing bytes after CBOR item at offset {offset}.")
    return val
