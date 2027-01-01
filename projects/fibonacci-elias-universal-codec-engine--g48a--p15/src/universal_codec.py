"""Bit-level Universal Integer Prefix Codecs: Elias Gamma, Elias Delta, and Fibonacci (Zeckendorf)."""
from __future__ import annotations
from typing import List


def _pack_bits(bits: str) -> bytes:
    pad = (8 - (len(bits) % 8)) % 8
    padded = bits + ("0" * pad)
    out = bytearray([pad])
    for i in range(0, len(padded), 8):
        out.append(int(padded[i:i + 8], 2))
    return bytes(out)


def _unpack_bits(data: bytes) -> str:
    if not data:
        raise ValueError("Empty bit payload")
    pad = data[0]
    if pad > 7:
        raise ValueError("Invalid bit padding header")
    bits = "".join(f"{b:08b}" for b in data[1:])
    if pad > len(bits):
        raise ValueError("Corrupted bit payload")
    return bits[:-pad] if pad else bits


def _check_positive_ints(nums: List[int]):
    for x in nums:
        if isinstance(x, bool) or not isinstance(x, int) or x < 1:
            raise ValueError("Universal codecs require positive integers >= 1")


def elias_gamma_encode(nums: List[int]) -> bytes:
    _check_positive_ints(nums)
    parts = []
    for x in nums:
        b = bin(x)[2:]
        parts.append("0" * (len(b) - 1) + b)
    return _pack_bits("".join(parts))


def elias_gamma_decode(data: bytes, max_count: int = 1_000_000) -> List[int]:
    bits = _unpack_bits(data)
    out, i, n = [], 0, len(bits)
    while i < n:
        if len(out) >= max_count:
            raise ValueError("Decoded count exceeded max_count")
        z = 0
        while i < n and bits[i] == "0":
            z += 1
            i += 1
        if i + z + 1 > n:
            raise ValueError("Truncated Elias-Gamma codeword")
        out.append(int(bits[i:i + z + 1], 2))
        i += z + 1
    return out


def elias_delta_encode(nums: List[int]) -> bytes:
    _check_positive_ints(nums)
    parts = []
    for x in nums:
        bx = bin(x)[2:]
        lx = len(bx)
        bl = bin(lx)[2:]
        parts.append("0" * (len(bl) - 1) + bl + bx[1:])
    return _pack_bits("".join(parts))


def elias_delta_decode(data: bytes, max_count: int = 1_000_000) -> List[int]:
    bits = _unpack_bits(data)
    out, i, n = [], 0, len(bits)
    while i < n:
        if len(out) >= max_count:
            raise ValueError("Decoded count exceeded max_count")
        z = 0
        while i < n and bits[i] == "0":
            z += 1
            i += 1
        if i + z + 1 > n:
            raise ValueError("Truncated Elias-Delta length prefix")
        lx = int(bits[i:i + z + 1], 2)
        i += z + 1
        rem = lx - 1
        if i + rem > n:
            raise ValueError("Truncated Elias-Delta payload")
        out.append(int("1" + bits[i:i + rem], 2))
        i += rem
    return out


def _fib_up_to(val: int) -> List[int]:
    fibs = [1, 2]
    while fibs[-1] <= val:
        fibs.append(fibs[-1] + fibs[-2])
    return fibs


def fibonacci_encode(nums: List[int]) -> bytes:
    _check_positive_ints(nums)
    if not nums:
        return _pack_bits("")
    fibs = _fib_up_to(max(nums))
    parts = []
    for x in nums:
        # Zeckendorf greedy decomposition
        idx = len(fibs) - 1
        while fibs[idx] > x:
            idx -= 1
        code = ["0"] * (idx + 1)
        rem = x
        while idx >= 0 and rem > 0:
            if fibs[idx] <= rem:
                code[idx] = "1"
                rem -= fibs[idx]
                idx -= 2
            else:
                idx -= 1
        parts.append("".join(code) + "1")
    return _pack_bits("".join(parts))


def fibonacci_decode(data: bytes, max_count: int = 1_000_000) -> List[int]:
    bits = _unpack_bits(data)
    out = []
    fibs = [1, 2]
    cur = 0
    idx = 0
    prev_one = False
    for ch in bits:
        if ch == "1":
            if prev_one:
                if len(out) >= max_count:
                    raise ValueError("Decoded count exceeded max_count")
                out.append(cur)
                cur = 0
                idx = 0
                prev_one = False
                continue
            while idx >= len(fibs):
                fibs.append(fibs[-1] + fibs[-2])
            cur += fibs[idx]
            prev_one = True
        else:
            prev_one = False
        idx += 1
    if cur != 0 or idx != 0:
        raise ValueError("Truncated Fibonacci codeword (missing 11 terminator)")
    return out
