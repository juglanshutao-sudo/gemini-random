#!/usr/bin/env python3
"""Pure-Python CRC-32 (IEEE), CRC-32C (Castagnoli), Adler-32 (RFC 1950), FNV-1a, and MurmurHash3 (V2 streaming)."""

import json
import struct


def _make_crc_table(poly_rev: int):
    tbl = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ poly_rev if (c & 1) else (c >> 1)
        tbl.append(c)
    return tbl


_CRC32_IEEE_TBL = _make_crc_table(0xEDB88320)
_CRC32C_CASTAGNOLI_TBL = _make_crc_table(0x82F63B78)


def crc32_ieee(data: bytes, init: int = 0) -> int:
    c = (init & 0xFFFFFFFF) ^ 0xFFFFFFFF
    for b in data:
        c = _CRC32_IEEE_TBL[(c ^ b) & 0xFF] ^ (c >> 8)
    return c ^ 0xFFFFFFFF


def crc32c_castagnoli(data: bytes, init: int = 0) -> int:
    c = (init & 0xFFFFFFFF) ^ 0xFFFFFFFF
    for b in data:
        c = _CRC32C_CASTAGNOLI_TBL[(c ^ b) & 0xFF] ^ (c >> 8)
    return c ^ 0xFFFFFFFF


def adler32_rfc1950(data: bytes, init: int = 1) -> int:
    MOD = 65521
    s1 = init & 0xFFFF
    s2 = (init >> 16) & 0xFFFF
    for b in data:
        s1 = (s1 + b) % MOD
        s2 = (s2 + s1) % MOD
    return (s2 << 16) | s1


def fnv1a_32(data: bytes, init: int = 0x811C9DC5) -> int:
    h = init & 0xFFFFFFFF
    for b in data:
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def fnv1a_64(data: bytes, init: int = 0xCBF29CE484222325) -> int:
    h = init & 0xFFFFFFFFFFFFFFFF
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def murmurhash3_x86_32(data: bytes, seed: int = 0) -> int:
    c1, c2 = 0xCC9E2D51, 0x1B873593
    length = len(data)
    h1 = seed & 0xFFFFFFFF
    nblocks = length // 4
    for i in range(nblocks):
        k1 = struct.unpack_from("<I", data, i * 4)[0]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF
        h1 ^= k1
        h1 = ((h1 << 13) | (h1 >> 19)) & 0xFFFFFFFF
        h1 = (h1 * 5 + 0xE6546B64) & 0xFFFFFFFF

    tail = data[nblocks * 4 :]
    k1 = 0
    if len(tail) == 3:
        k1 ^= tail[2] << 16
    if len(tail) >= 2:
        k1 ^= tail[1] << 8
    if len(tail) >= 1:
        k1 ^= tail[0]
        k1 = (k1 * c1) & 0xFFFFFFFF
        k1 = ((k1 << 15) | (k1 >> 17)) & 0xFFFFFFFF
        k1 = (k1 * c2) & 0xFFFFFFFF
        h1 ^= k1

    h1 ^= length
    h1 ^= h1 >> 16
    h1 = (h1 * 0x85EBCA6B) & 0xFFFFFFFF
    h1 ^= h1 >> 13
    h1 = (h1 * 0xC2B2AE35) & 0xFFFFFFFF
    h1 ^= h1 >> 16
    return h1


def avalanche_score(hash_fn, payload: bytes = b"gemini-random-checksum-avalanche-test", out_bits: int = 32) -> float:
    """Average fraction of out_bits output bits flipped per 1-bit input flip (ideal = 0.50)."""
    base = hash_fn(payload)
    total_bits = len(payload) * 8
    flipped = 0
    ba = bytearray(payload)
    for byte_i in range(len(payload)):
        for bit_i in range(8):
            ba[byte_i] ^= 1 << bit_i
            h2 = hash_fn(bytes(ba))
            ba[byte_i] ^= 1 << bit_i
            flipped += (base ^ h2).bit_count()
    return flipped / (total_bits * float(out_bits))


def demo():
    check = b"123456789"
    out = {
        "check_123456789": {
            "crc32_ieee": hex(crc32_ieee(check)),
            "crc32c_castagnoli": hex(crc32c_castagnoli(check)),
            "adler32": hex(adler32_rfc1950(check)),
            "fnv1a_32": hex(fnv1a_32(check)),
            "fnv1a_64": hex(fnv1a_64(check)),
            "murmurhash3_32": hex(murmurhash3_x86_32(check, 0)),
        },
        "avalanche_ratio": {
            "crc32_ieee": round(avalanche_score(crc32_ieee, out_bits=32), 4),
            "crc32c_castagnoli": round(avalanche_score(crc32c_castagnoli, out_bits=32), 4),
            "adler32": round(avalanche_score(adler32_rfc1950, out_bits=32), 4),
            "fnv1a_32": round(avalanche_score(fnv1a_32, out_bits=32), 4),
            "fnv1a_64": round(avalanche_score(fnv1a_64, out_bits=64), 4),
            "murmurhash3_32": round(avalanche_score(murmurhash3_x86_32, out_bits=32), 4),
        },
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    demo()
