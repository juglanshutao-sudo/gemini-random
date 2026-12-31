import struct
from typing import List, Tuple, Union

WIRE_VARINT = 0
WIRE_I64 = 1
WIRE_LEN = 2
WIRE_I32 = 5


def _require_int(v, name: str):
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"{name} must be int (not bool), got {type(v).__name__}")


def zigzag_encode(n: int, bits: int = 64) -> int:
    _require_int(n, "n")
    if bits not in (32, 64):
        raise ValueError("bits must be 32 or 64")
    lo, hi = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
    if not (lo <= n <= hi):
        raise ValueError(f"Value {n} out of signed {bits}-bit range")
    return ((n << 1) ^ (n >> (bits - 1))) & ((1 << bits) - 1)


def zigzag_decode(u: int) -> int:
    _require_int(u, "u")
    if u < 0 or u >= (1 << 64):
        raise ValueError("Unsigned 64-bit value expected")
    return (u >> 1) ^ -(u & 1)


def encode_varint(u: int) -> bytes:
    _require_int(u, "u")
    if u < 0 or u >= (1 << 64):
        raise ValueError("Varint must be in [0, 2^64 - 1]")
    out = bytearray()
    while u >= 0x80:
        out.append((u & 0x7F) | 0x80)
        u >>= 7
    out.append(u)
    return bytes(out)


def decode_varint(buf: bytes, offset: int = 0) -> Tuple[int, int]:
    if isinstance(buf, str):
        raise TypeError("Expected bytes-like object, got str")
    mv = memoryview(buf)
    res = 0
    shift = 0
    pos = offset
    while pos < len(mv):
        b = mv[pos]
        pos += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80):
            if shift > 0 and b == 0:
                raise ValueError("Overlong non-canonical varint")
            if res >= (1 << 64):
                raise ValueError("Varint overflow (>64 bits)")
            return res, pos
        shift += 7
        if shift > 63:
            raise ValueError("Varint exceeds 10 bytes")
    raise ValueError("Truncated varint")


def encode_fields(fields: List[Tuple[int, int, Union[int, float, bytes]]]) -> bytes:
    out = bytearray()
    for fnum, wtype, val in fields:
        _require_int(fnum, "fnum")
        if fnum <= 0 or fnum >= (1 << 29):
            raise ValueError(f"Invalid field number: {fnum}")
        out.extend(encode_varint((fnum << 3) | wtype))
        if wtype == WIRE_VARINT:
            _require_int(val, "varint value")
            out.extend(encode_varint(val))
        elif wtype == WIRE_I64:
            if isinstance(val, bool):
                raise TypeError("I64 value must not be bool")
            out.extend(struct.pack("<Q", val) if isinstance(val, int) else struct.pack("<d", float(val)))
        elif wtype == WIRE_LEN:
            if isinstance(val, str):
                raise TypeError("LEN value must be bytes-like")
            raw = val if isinstance(val, (bytes, bytearray)) else bytes(val)
            out.extend(encode_varint(len(raw)))
            out.extend(raw)
        elif wtype == WIRE_I32:
            if isinstance(val, bool):
                raise TypeError("I32 value must not be bool")
            out.extend(struct.pack("<I", val) if isinstance(val, int) else struct.pack("<f", float(val)))
        else:
            raise ValueError(f"Unsupported wire type: {wtype}")
    return bytes(out)


def decode_fields(buf: bytes) -> List[Tuple[int, int, Union[int, bytes]]]:
    if isinstance(buf, str):
        raise TypeError("Expected bytes-like object, got str")
    mv = memoryview(buf)
    pos = 0
    n = len(mv)
    res = []
    while pos < n:
        tag, pos = decode_varint(mv, pos)
        fnum, wtype = tag >> 3, tag & 0x07
        if fnum == 0:
            raise ValueError("Field number 0 is illegal in protobuf wire format")
        if wtype == WIRE_VARINT:
            v, pos = decode_varint(mv, pos)
            res.append((fnum, wtype, v))
        elif wtype == WIRE_I64:
            if pos + 8 > n:
                raise ValueError("Truncated I64 field")
            res.append((fnum, wtype, struct.unpack("<Q", mv[pos:pos + 8])[0]))
            pos += 8
        elif wtype == WIRE_LEN:
            ln, pos = decode_varint(mv, pos)
            if pos + ln > n:
                raise ValueError("Truncated LEN field")
            res.append((fnum, wtype, bytes(mv[pos:pos + ln])))
            pos += ln
        elif wtype == WIRE_I32:
            if pos + 4 > n:
                raise ValueError("Truncated I32 field")
            res.append((fnum, wtype, struct.unpack("<I", mv[pos:pos + 4])[0]))
            pos += 4
        else:
            raise ValueError(f"Unsupported wire type: {wtype}")
    return res
