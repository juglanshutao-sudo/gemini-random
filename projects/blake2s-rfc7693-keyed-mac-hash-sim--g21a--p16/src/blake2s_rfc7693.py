"""Pure-Python RFC 7693 BLAKE2s Cryptographic Hash & Keyed MAC reference implementation."""
from __future__ import annotations

import struct

MASK32 = 0xFFFFFFFF
IV = (
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
)
SIGMA = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15),
    (14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3),
    (11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4),
    (7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8),
    (9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13),
    (2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9),
    (12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11),
    (13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10),
    (6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5),
    (10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0),
)


def _rotr32(v: int, n: int) -> int:
    return ((v >> n) | ((v << (32 - n)) & MASK32)) & MASK32


def _g(v: list[int], a: int, b: int, c: int, d: int, x: int, y: int):
    v[a] = (v[a] + v[b] + x) & MASK32; v[d] = _rotr32(v[d] ^ v[a], 16)
    v[c] = (v[c] + v[d]) & MASK32;     v[b] = _rotr32(v[b] ^ v[c], 12)
    v[a] = (v[a] + v[b] + y) & MASK32; v[d] = _rotr32(v[d] ^ v[a], 8)
    v[c] = (v[c] + v[d]) & MASK32;     v[b] = _rotr32(v[b] ^ v[c], 7)


def _compress(h: list[int], block: bytes, t: int, last: bool):
    m = struct.unpack("<16I", block)
    v = list(h) + list(IV)
    v[12] ^= (t & MASK32)
    v[13] ^= ((t >> 32) & MASK32)
    if last:
        v[14] ^= MASK32
    for r in range(10):
        s = SIGMA[r]
        _g(v, 0, 4, 8, 12, m[s[0]], m[s[1]])
        _g(v, 1, 5, 9, 13, m[s[2]], m[s[3]])
        _g(v, 2, 6, 10, 14, m[s[4]], m[s[5]])
        _g(v, 3, 7, 11, 15, m[s[6]], m[s[7]])
        _g(v, 0, 5, 10, 15, m[s[8]], m[s[9]])
        _g(v, 1, 6, 11, 12, m[s[10]], m[s[11]])
        _g(v, 2, 7, 8, 13, m[s[12]], m[s[13]])
        _g(v, 3, 4, 9, 14, m[s[14]], m[s[15]])
    for i in range(8):
        h[i] ^= v[i] ^ v[i + 8]


def blake2s(data: bytes, digest_size: int = 32, key: bytes = b"") -> bytes:
    if not (1 <= digest_size <= 32):
        raise ValueError("BLAKE2s digest_size must be in [1, 32]")
    if len(key) > 32:
        raise ValueError("BLAKE2s key length must be <= 32 bytes")
    h = list(IV)
    h[0] ^= 0x01010000 ^ (len(key) << 8) ^ digest_size
    buf = bytearray()
    if key:
        buf.extend(key + b"\x00" * (64 - len(key)))
    buf.extend(data)
    t = 0
    if len(buf) == 0:
        _compress(h, b"\x00" * 64, 0, True)
    else:
        off = 0
        while len(buf) - off > 64:
            t += 64
            _compress(h, bytes(buf[off:off + 64]), t, False)
            off += 64
        rem = bytes(buf[off:])
        t += len(rem)
        _compress(h, rem + b"\x00" * (64 - len(rem)), t, True)
    return struct.pack("<8I", *h)[:digest_size]
