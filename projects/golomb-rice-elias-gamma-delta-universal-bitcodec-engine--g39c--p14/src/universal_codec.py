"""Golomb-Rice & Elias Gamma/Delta Universal Bit-Codec Engine (V2 hardened)."""
from __future__ import annotations
import math
from typing import Tuple


def _chk_int(v, name: str, lo: int = 0) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < lo:
        raise ValueError(f"{name} must be int >= {lo}")
    return v


def _chk_bits(bits: str, pos: int = 0) -> None:
    if not isinstance(bits, str):
        raise ValueError("bits must be a string")
    if isinstance(pos, bool) or not isinstance(pos, int) or pos < 0:
        raise ValueError("pos must be int >= 0")
    if any(ch not in ("0", "1") for ch in bits):
        raise ValueError("bits must contain only '0' and '1'")


def elias_gamma_encode(n: int) -> str:
    n = _chk_int(n, "n", lo=1)
    b = bin(n)[2:]
    return "0" * (len(b) - 1) + b


def elias_gamma_decode(bits: str, pos: int = 0) -> Tuple[int, int]:
    _chk_bits(bits, pos)
    z = 0
    while pos + z < len(bits) and bits[pos + z] == "0":
        z += 1
    end = pos + 2 * z + 1
    if end > len(bits):
        raise ValueError("truncated elias gamma code")
    return int(bits[pos + z : end], 2), end


def elias_delta_encode(n: int) -> str:
    n = _chk_int(n, "n", lo=1)
    b = bin(n)[2:]
    return elias_gamma_encode(len(b)) + b[1:]


def elias_delta_decode(bits: str, pos: int = 0) -> Tuple[int, int]:
    _chk_bits(bits, pos)
    L, p = elias_gamma_decode(bits, pos)
    rem = L - 1
    if p + rem > len(bits):
        raise ValueError("truncated elias delta code")
    val = int("1" + bits[p : p + rem], 2)
    return val, p + rem


def golomb_encode(n: int, m: int) -> str:
    n = _chk_int(n, "n", lo=0)
    m = _chk_int(m, "m", lo=1)
    q, r = divmod(n, m)
    unary = "1" * q + "0"
    if m == 1:
        return unary
    b = int(math.ceil(math.log2(m)))
    cutoff = (1 << b) - m
    if r < cutoff:
        rem = format(r, f"0{b - 1}b") if b > 1 else ""
    else:
        rem = format(r + cutoff, f"0{b}b")
    return unary + rem


def golomb_decode(bits: str, m: int, pos: int = 0) -> Tuple[int, int]:
    _chk_bits(bits, pos)
    m = _chk_int(m, "m", lo=1)
    q = 0
    while pos + q < len(bits) and bits[pos + q] == "1":
        q += 1
    if pos + q >= len(bits):
        raise ValueError("truncated golomb unary")
    p = pos + q + 1
    if m == 1:
        return q, p
    b = int(math.ceil(math.log2(m)))
    cutoff = (1 << b) - m
    if b == 1:
        r = 0
    else:
        if p + (b - 1) > len(bits):
            raise ValueError("truncated golomb remainder")
        r = int(bits[p : p + b - 1], 2)
        p += b - 1
    if r >= cutoff:
        if p >= len(bits):
            raise ValueError("truncated golomb extended bit")
        r = (r << 1) + int(bits[p]) - cutoff
        p += 1
    return q * m + r, p


def rice_encode(n: int, k: int) -> str:
    n = _chk_int(n, "n", lo=0)
    k = _chk_int(k, "k", lo=0)
    return golomb_encode(n, 1 << k)


def rice_decode(bits: str, k: int, pos: int = 0) -> Tuple[int, int]:
    k = _chk_int(k, "k", lo=0)
    return golomb_decode(bits, 1 << k, pos)


def pack_bits(bitstr: str) -> bytes:
    _chk_bits(bitstr, 0)
    pad = (8 - (len(bitstr) % 8)) % 8
    padded = bitstr + ("0" * pad)
    out = bytearray([pad])
    for i in range(0, len(padded), 8):
        out.append(int(padded[i : i + 8], 2))
    return bytes(out)


def unpack_bits(data: bytes) -> str:
    if not data:
        raise ValueError("empty packed bitstream")
    pad = data[0]
    if pad > 7:
        raise ValueError("invalid padding byte")
    bits = "".join(format(b, "08b") for b in data[1:])
    return bits[:-pad] if pad else bits
