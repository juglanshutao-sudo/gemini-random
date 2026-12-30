"""From-scratch NIST FIPS 202 SHA-3 (Keccak-f[1600]) & SHAKE128/256 XOF."""

from __future__ import annotations

import struct

MASK64 = 0xFFFFFFFFFFFFFFFF
RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]
RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]


def _rotl64(x: int, n: int) -> int:
    return ((x << n) | (x >> (64 - n))) & MASK64


def keccak_f1600(state: list[int]) -> list[int]:
    A = [[state[x + 5 * y] for y in range(5)] for x in range(5)]
    for rc in RC:
        C = [A[x][0] ^ A[x][1] ^ A[x][2] ^ A[x][3] ^ A[x][4] for x in range(5)]
        D = [C[(x - 1) % 5] ^ _rotl64(C[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                A[x][y] ^= D[x]
        B = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                B[y][(2 * x + 3 * y) % 5] = _rotl64(A[x][y], RHO[x][y])
        for x in range(5):
            for y in range(5):
                A[x][y] = B[x][y] ^ ((~B[(x + 1) % 5][y] & MASK64) & B[(x + 2) % 5][y])
        A[0][0] ^= rc
    return [A[x][y] for y in range(5) for x in range(5)]


def _sponge(data: bytes, rate_bytes: int, domain_sep: int, out_len: int) -> bytes:
    state = [0] * 25
    padded = bytearray(data)
    padded.append(domain_sep)
    while len(padded) % rate_bytes != 0:
        padded.append(0)
    padded[-1] ^= 0x80
    for off in range(0, len(padded), rate_bytes):
        block = padded[off : off + rate_bytes]
        lanes = struct.unpack(f"<{rate_bytes // 8}Q", block)
        for i, v in enumerate(lanes):
            state[i] ^= v
        state = keccak_f1600(state)
    out = bytearray()
    while len(out) < out_len:
        out.extend(struct.pack("<25Q", *state)[:rate_bytes])
        if len(out) < out_len:
            state = keccak_f1600(state)
    return bytes(out[:out_len])


def sha3_256(data: bytes) -> bytes:
    return _sponge(data, rate_bytes=136, domain_sep=0x06, out_len=32)


def sha3_512(data: bytes) -> bytes:
    return _sponge(data, rate_bytes=72, domain_sep=0x06, out_len=64)


def _chk_len(n):
    if n < 0: raise ValueError('out_len must be >= 0')

def shake_128(data: bytes, out_len: int) -> bytes:
    if out_len < 0:
        raise ValueError('out_len must be >= 0')
    return _sponge(data, rate_bytes=168, domain_sep=0x1F, out_len=out_len)


def shake_256(data: bytes, out_len: int) -> bytes:
    if out_len < 0:
        raise ValueError('out_len must be >= 0')
    return _sponge(data, rate_bytes=136, domain_sep=0x1F, out_len=out_len)

def sha3_224(msg: bytes) -> bytes:
    return _sponge(msg, 144, 0x06, 28)

def sha3_384(msg: bytes) -> bytes:
    return _sponge(msg, 104, 0x06, 48)
