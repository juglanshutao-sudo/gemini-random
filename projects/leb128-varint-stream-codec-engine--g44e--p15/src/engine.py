"""Unsigned & Signed LEB128 (DWARF / WebAssembly) streaming varint codec with strict bounds & overlong checks."""
from __future__ import annotations


def encode_uleb128(value: int) -> bytes:
    """Encode non-negative integer as minimal unsigned LEB128 bytes."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("value must be an int")
    if value < 0:
        raise ValueError("unsigned LEB128 requires value >= 0")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value != 0:
            byte |= 0x80
        out.append(byte)
        if value == 0:
            break
    return bytes(out)


def decode_uleb128(data: bytes | bytearray, offset: int = 0, max_bits: int | None = 64, reject_overlong: bool = True) -> tuple[int, int]:
    """Decode unsigned LEB128 from data[offset:], returning (value, next_offset)."""
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError("offset must be a non-negative int")
    if max_bits is not None and (isinstance(max_bits, bool) or not isinstance(max_bits, int) or max_bits < 1):
        raise ValueError("max_bits must be an int >= 1")
    result = 0
    shift = 0
    pos = offset
    n = len(data)
    while True:
        if pos >= n:
            raise ValueError("truncated ULEB128 stream")
        b = data[pos]
        pos += 1
        low = b & 0x7F
        if max_bits is not None:
            if shift >= max_bits:
                raise OverflowError(f"ULEB128 exceeds {max_bits}-bit limit")
            rem = max_bits - shift
            if rem < 7 and (low >> rem) != 0:
                raise OverflowError(f"ULEB128 unused high bits non-zero for {max_bits}-bit integer")
        result |= low << shift
        if (b & 0x80) == 0:
            if reject_overlong and pos - offset > 1 and low == 0:
                raise ValueError("overlong non-canonical ULEB128 encoding")
            return result, pos
        shift += 7


def encode_sleb128(value: int) -> bytes:
    """Encode signed integer as minimal two's-complement signed LEB128 bytes."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("value must be an int")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        sign_bit = byte & 0x40
        if (value == 0 and sign_bit == 0) or (value == -1 and sign_bit != 0):
            out.append(byte)
            break
        out.append(byte | 0x80)
    return bytes(out)


def decode_sleb128(data: bytes | bytearray, offset: int = 0, max_bits: int | None = 64, reject_overlong: bool = True) -> tuple[int, int]:
    """Decode signed LEB128 from data[offset:], returning (value, next_offset)."""
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError("offset must be a non-negative int")
    if max_bits is not None and (isinstance(max_bits, bool) or not isinstance(max_bits, int) or max_bits < 1):
        raise ValueError("max_bits must be an int >= 1")
    result = 0
    shift = 0
    pos = offset
    n = len(data)
    while True:
        if pos >= n:
            raise ValueError("truncated SLEB128 stream")
        b = data[pos]
        pos += 1
        if max_bits is not None and shift >= max_bits:
            raise OverflowError(f"SLEB128 exceeds {max_bits}-bit limit")
        low = b & 0x7F
        result |= low << shift
        shift += 7
        if (b & 0x80) == 0:
            if b & 0x40:
                result -= 1 << shift
            if max_bits is not None:
                lo_bound = -(1 << (max_bits - 1))
                hi_bound = (1 << (max_bits - 1)) - 1
                if not (lo_bound <= result <= hi_bound):
                    raise OverflowError(f"SLEB128 value out of signed {max_bits}-bit range")
            if reject_overlong and encode_sleb128(result) != bytes(data[offset:pos]):
                raise ValueError("overlong non-canonical SLEB128 encoding")
            return result, pos


def encode_stream(values: list[int], signed: bool = False) -> bytes:
    fn = encode_sleb128 if signed else encode_uleb128
    return b"".join(fn(v) for v in values)


def decode_stream(data: bytes, signed: bool = False, max_bits: int | None = 64, reject_overlong: bool = True) -> list[int]:
    fn = decode_sleb128 if signed else decode_uleb128
    out: list[int] = []
    pos = 0
    while pos < len(data):
        val, pos = fn(data, pos, max_bits=max_bits, reject_overlong=reject_overlong)
        out.append(val)
    return out
