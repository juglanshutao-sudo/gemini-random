"""Pure-Python SipHash-c-d (SipHash-2-4 and SipHash-1-3) 64-bit & 128-bit keyed PRF."""

import struct

MASK64 = (1 << 64) - 1


def _rotl64(x: int, b: int) -> int:
    return ((x << b) | (x >> (64 - b))) & MASK64


def _sipround(v0: int, v1: int, v2: int, v3: int) -> tuple[int, int, int, int]:
    v0 = (v0 + v1) & MASK64
    v1 = _rotl64(v1, 13) ^ v0
    v0 = _rotl64(v0, 32)
    v2 = (v2 + v3) & MASK64
    v3 = _rotl64(v3, 16) ^ v2
    v0 = (v0 + v3) & MASK64
    v3 = _rotl64(v3, 21) ^ v0
    v2 = (v2 + v1) & MASK64
    v1 = _rotl64(v1, 17) ^ v2
    v2 = _rotl64(v2, 32)
    return v0, v1, v2, v3


def siphash(key: bytes, msg: bytes, c_rounds: int = 2, d_rounds: int = 4, out_bits: int = 64) -> bytes:
    """Compute SipHash-c-d returning 8 bytes (64-bit) or 16 bytes (128-bit) little-endian."""
    if not isinstance(key, (bytes, bytearray)) or len(key) != 16:
        raise ValueError("SipHash key must be exactly 16 bytes")
    if not isinstance(msg, (bytes, bytearray)):
        raise ValueError("msg must be bytes or bytearray")
    if isinstance(out_bits, bool) or not isinstance(out_bits, int) or out_bits not in (64, 128):
        raise ValueError("out_bits must be int 64 or 128")
    if isinstance(c_rounds, bool) or isinstance(d_rounds, bool) or not isinstance(c_rounds, int) or not isinstance(d_rounds, int) or c_rounds < 1 or d_rounds < 1:
        raise ValueError("c_rounds and d_rounds must be int >= 1")

    k0, k1 = struct.unpack("<QQ", key)
    v0 = 0x736F6D6570736575 ^ k0
    v1 = 0x646F72616E646F6D ^ k1
    v2 = 0x6C7967656E657261 ^ k0
    v3 = 0x7465646279746573 ^ k1
    if out_bits == 128:
        v1 ^= 0xEE

    n = len(msg)
    full_blocks = n // 8
    for i in range(full_blocks):
        m = struct.unpack_from("<Q", msg, i * 8)[0]
        v3 ^= m
        for _ in range(c_rounds):
            v0, v1, v2, v3 = _sipround(v0, v1, v2, v3)
        v0 ^= m

    b = (n & 0xFF) << 56
    rem = msg[full_blocks * 8:]
    for idx, byte_val in enumerate(rem):
        b |= byte_val << (8 * idx)
    v3 ^= b
    for _ in range(c_rounds):
        v0, v1, v2, v3 = _sipround(v0, v1, v2, v3)
    v0 ^= b

    v2 ^= 0xEE if out_bits == 128 else 0xFF
    for _ in range(d_rounds):
        v0, v1, v2, v3 = _sipround(v0, v1, v2, v3)
    h0 = v0 ^ v1 ^ v2 ^ v3
    if out_bits == 64:
        return struct.pack("<Q", h0)

    v1 ^= 0xDD
    for _ in range(d_rounds):
        v0, v1, v2, v3 = _sipround(v0, v1, v2, v3)
    h1 = v0 ^ v1 ^ v2 ^ v3
    return struct.pack("<QQ", h0, h1)


def siphash24_u64(key: bytes, msg: bytes) -> int:
    return struct.unpack("<Q", siphash(key, msg, 2, 4, 64))[0]


def siphash13_u64(key: bytes, msg: bytes) -> int:
    return struct.unpack("<Q", siphash(key, msg, 1, 3, 64))[0]
