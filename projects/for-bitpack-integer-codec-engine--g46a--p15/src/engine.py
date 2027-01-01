"""Frame-of-Reference (FOR), Delta, ZigZag & Fixed-Width Bit-Packing Columnar Integer Codec."""

from __future__ import annotations

import struct
from typing import List, Sequence

INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1


def _check_int(v: int, name: str = "value") -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"{name} must be an int (not bool)")
    return v


def _check_int64(v: int, name: str = "value") -> int:
    _check_int(v, name)
    if v < INT64_MIN or v > INT64_MAX:
        raise ValueError(f"{name} out of signed 64-bit integer range: {v}")
    return v


def zigzag_encode(n: int) -> int:
    _check_int(n, "n")
    return (n << 1) if n >= 0 else ((-n << 1) - 1)


def zigzag_decode(u: int) -> int:
    _check_int(u, "u")
    if u < 0:
        raise ValueError("ZigZag unsigned input must be >= 0")
    return (u >> 1) ^ -(u & 1)


def pack_fixed_width(values: Sequence[int], bit_width: int) -> bytes:
    _check_int(bit_width, "bit_width")
    if bit_width < 0:
        raise ValueError("bit_width must be >= 0")
    if bit_width == 0:
        for v in values:
            _check_int(v, "value")
            if v != 0:
                raise ValueError("Non-zero value cannot be packed with bit_width=0")
        return b""
    limit = 1 << bit_width
    out = bytearray()
    acc = 0
    bits = 0
    for v in values:
        _check_int(v, "value")
        if v < 0 or v >= limit:
            raise ValueError(f"Value {v} out of range for bit_width={bit_width}")
        acc = (acc << bit_width) | v
        bits += bit_width
        while bits >= 8:
            bits -= 8
            out.append((acc >> bits) & 0xFF)
            acc &= (1 << bits) - 1
    if bits > 0:
        out.append((acc << (8 - bits)) & 0xFF)
    return bytes(out)


def unpack_fixed_width(data: bytes, count: int, bit_width: int) -> List[int]:
    _check_int(count, "count")
    _check_int(bit_width, "bit_width")
    if count < 0 or bit_width < 0:
        raise ValueError("count and bit_width must be >= 0")
    if bit_width == 0:
        return [0] * count
    needed_bits = count * bit_width
    if len(data) * 8 < needed_bits:
        raise ValueError("Truncated bit-packed buffer")
    mask = (1 << bit_width) - 1
    out: List[int] = []
    acc = 0
    bits = 0
    idx = 0
    for _ in range(count):
        while bits < bit_width:
            acc = (acc << 8) | data[idx]
            idx += 1
            bits += 8
        bits -= bit_width
        out.append((acc >> bits) & mask)
        acc &= (1 << bits) - 1
    return out


def encode_for_block(values: Sequence[int]) -> bytes:
    """Frame-of-Reference block: [count:u32][min_val:i64][bit_width:u8][packed offsets]."""
    if not values:
        return struct.pack(">IqB", 0, 0, 0)
    vals = [_check_int64(v, "value") for v in values]
    mn = min(vals)
    offsets = [v - mn for v in vals]
    bw = max(offsets).bit_length()
    return struct.pack(">IqB", len(vals), mn, bw) + pack_fixed_width(offsets, bw)


def decode_for_block(blob: bytes) -> List[int]:
    if len(blob) < 13:
        raise ValueError("Truncated FOR block header")
    count, mn, bw = struct.unpack(">IqB", blob[:13])
    if count == 0:
        if len(blob) != 13:
            raise ValueError("Unexpected trailing bytes in empty FOR block")
        return []
    expected_bytes = (count * bw + 7) // 8 if bw > 0 else 0
    if len(blob) != 13 + expected_bytes:
        raise ValueError(f"FOR block length mismatch: expected {13 + expected_bytes}, got {len(blob)}")
    offsets = unpack_fixed_width(blob[13:], count, bw)
    return [mn + o for o in offsets]


def encode_delta_zigzag_block(values: Sequence[int]) -> bytes:
    """Delta + ZigZag + Bit-Packing block: [count:u32][first:i64][bit_width:u8][packed zigzag deltas]."""
    if not values:
        return struct.pack(">IqB", 0, 0, 0)
    vals = [_check_int64(v, "value") for v in values]
    first = vals[0]
    deltas = [zigzag_encode(vals[i] - vals[i - 1]) for i in range(1, len(vals))]
    bw = max(deltas).bit_length() if deltas else 0
    return struct.pack(">IqB", len(vals), first, bw) + pack_fixed_width(deltas, bw)


def decode_delta_zigzag_block(blob: bytes) -> List[int]:
    if len(blob) < 13:
        raise ValueError("Truncated Delta-ZigZag block header")
    count, first, bw = struct.unpack(">IqB", blob[:13])
    if count == 0:
        if len(blob) != 13:
            raise ValueError("Unexpected trailing bytes in empty Delta-ZigZag block")
        return []
    expected_bytes = ((count - 1) * bw + 7) // 8 if bw > 0 else 0
    if len(blob) != 13 + expected_bytes:
        raise ValueError(f"Delta-ZigZag block length mismatch: expected {13 + expected_bytes}, got {len(blob)}")
    zz = unpack_fixed_width(blob[13:], count - 1, bw)
    out = [first]
    cur = first
    for u in zz:
        cur += zigzag_decode(u)
        out.append(cur)
    return out
