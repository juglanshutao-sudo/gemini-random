"""RFC 7748 X25519 Constant-Time Montgomery Ladder (V2 — §6.1 all-zero shared-secret rejection)."""
from __future__ import annotations

import hmac

P = (1 << 255) - 19
A24 = 121665
ZERO_32 = bytes(32)


def is_all_zero(buf: bytes) -> bool:
    return hmac.compare_digest(buf, ZERO_32)


def decode_scalar_25519(k: bytes) -> int:
    if len(k) != 32:
        raise ValueError("Scalar must be 32 bytes")
    b = bytearray(k)
    b[0] &= 248
    b[31] &= 127
    b[31] |= 64
    return int.from_bytes(b, "little")


def decode_u_coordinate(u: bytes) -> int:
    if len(u) != 32:
        raise ValueError("u-coordinate must be 32 bytes")
    b = bytearray(u)
    b[31] &= 127
    return int.from_bytes(b, "little") % P


def encode_u_coordinate(u: int) -> bytes:
    return (u % P).to_bytes(32, "little")


def cswap(swap: int, x2: int, x3: int) -> tuple[int, int]:
    mask = -swap
    dummy = mask & (x2 ^ x3)
    return x2 ^ dummy, x3 ^ dummy


def x25519(k_bytes: bytes, u_bytes: bytes, reject_zero_output: bool = False) -> bytes:
    k = decode_scalar_25519(k_bytes)
    x_1 = decode_u_coordinate(u_bytes)
    x_2, z_2 = 1, 0
    x_3, z_3 = x_1, 1
    swap = 0
    for t in range(254, -1, -1):
        k_t = (k >> t) & 1
        swap ^= k_t
        x_2, x_3 = cswap(swap, x_2, x_3)
        z_2, z_3 = cswap(swap, z_2, z_3)
        swap = k_t

        A = (x_2 + z_2) % P
        AA = (A * A) % P
        B = (x_2 - z_2) % P
        BB = (B * B) % P
        E = (AA - BB) % P
        C = (x_3 + z_3) % P
        D = (x_3 - z_3) % P
        DA = (D * A) % P
        CB = (C * B) % P
        x_3 = pow(DA + CB, 2, P)
        z_3 = (x_1 * pow(DA - CB, 2, P)) % P
        x_2 = (AA * BB) % P
        z_2 = (E * (AA + A24 * E)) % P

    x_2, x_3 = cswap(swap, x_2, x_3)
    z_2, z_3 = cswap(swap, z_2, z_3)
    res = encode_u_coordinate((x_2 * pow(z_2, P - 2, P)) % P)
    if reject_zero_output and is_all_zero(res):
        raise ValueError("All-zero X25519 shared secret (low-order peer point rejected per RFC 7748 §6.1)")
    return res
