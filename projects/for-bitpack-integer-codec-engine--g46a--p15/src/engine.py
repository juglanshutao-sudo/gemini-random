"""Frame-of-Reference (FOR) + Delta + ZigZag + Fixed-Width Bit-Packing columnar integer codec."""

from __future__ import annotations

import struct
from typing import List, Sequence


def zigzag_encode(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    return (n << 1) if n >= 0 else ((-n) << 1) - 1


def zigzag_decode(u: int) -> int:
    if isinstance(u, bool) or not isinstance(u, int) or u < 0:
        raise ValueError("u must be a non-negative integer")
    return (u >> 1) ^ -(u & 1)


def pack_fixed_width(values: Sequence[int], bit_width: int) -> bytes:
    if isinstance(bit_width, bool) or not isinstance(bit_width, int) or bit_width < 0:
        raise ValueError("bit_width must be >= 0")
    if bit_width == 0 or not values:
        return b""
    mask = (1 << bit_width) - 1
    acc = 0
    nbits = 0
    out = bytearray()
    for v in values:
        if v < 0 or v > mask:
            raise ValueError(f"Value {v} does not fit in {bit_width} bits")
        acc = (acc << bit_width) | v
        nbits += bit_width
        while nbits >= 8:
            nbits -= 8
            out.append((acc >> nbits) & 0xFF)
        acc &= (1 << nbits) - 1 if nbits else 0
    if nbits > 0:
        out.append((acc << (8 - nbits)) & 0xFF)
    return bytes(out)


def unpack_fixed_width(data: bytes, count: int, bit_width: int) -> List[int]:
    if count < 0 or bit_width < 0:
        raise ValueError("count and bit_width must be >= 0")
    if count == 0:
        return []
    if bit_width == 0:
        return [0] * count
    needed_bytes = (count * bit_width + 7) // 8
    if len(data) < needed_bytes:
        raise ValueError("Truncated bit-packed buffer")
    out: List[int] = []
    acc = 0
    nbits = 0
    pos = 0
    mask = (1 << bit_width) - 1
    for _ in range(count):
        while nbits < bit_width:
            acc = (acc << 8) | data[pos]
            pos += 1
            nbits += 8
        nbits -= bit_width
        out.append((acc >> nbits) & mask)
        acc &= (1 << nbits) - 1 if nbits else 0
    return out


def encode_for_block(values: Sequence[int]) -> bytes:
    """Encode arbitrary signed 64-bit integer block with Frame-of-Reference min-offset bit-packing."""
    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError("values must contain integers")
    n = len(values)
    if n == 0:
        return struct.pack(">IqB", 0, 0, 0)
    mn = min(values)
    offsets = [v - mn for v in values]
    mx = max(offsets)
    bw = mx.bit_length()
    return struct.pack(">IqB", n, mn, bw) + pack_fixed_width(offsets, bw)


def decode_for_block(blob: bytes) -> List[int]:
    if len(blob) < 13:
        raise ValueError("Truncated FOR block header")
    n, mn, bw = struct.unpack(">IqB", blob[:13])
    offsets = unpack_fixed_width(blob[13:], n, bw)
    return [mn + o for o in offsets]


def encode_delta_zigzag_block(values: Sequence[int]) -> bytes:
    """Encode sorted or smooth signed integer series using Delta + ZigZag + FOR bit-packing."""
    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError("values must contain integers")
    n = len(values)
    if n == 0:
        return struct.pack(">IqB", 0, 0, 0)
    first = values[0]
    deltas = [zigzag_encode(values[i] - values[i - 1]) for i in range(1, n)]
    bw = max(deltas).bit_length() if deltas else 0
    return struct.pack(">IqB", n, first, bw) + pack_fixed_width(deltas, bw)


def decode_delta_zigzag_block(blob: bytes) -> List[int]:
    if len(blob) < 13:
        raise ValueError("Truncated Delta-ZigZag block header")
    n, first, bw = struct.unpack(">IqB", blob[:13])
    if n == 0:
        return []
    deltas = unpack_fixed_width(blob[13:], n - 1, bw)
    out = [first]
    cur = first
    for d in deltas:
        cur += zigzag_decode(d)
        out.append(cur)
    return out
