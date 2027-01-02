"""Exact & floating-point polynomial multiplication: Schoolbook, Karatsuba, FFT, NTT (V2 Hardened).

V2 fixes (R1/R2/R3):
- Direct cos/sin twiddle angles in FFT (avoids cumulative w *= wlen rounding drift).
- Strict NTT modulus/size validation: exposes root parameter and checks (mod - 1) % size == 0.
"""
from __future__ import annotations
import math
from typing import List

NTT_MOD = 998244353
NTT_ROOT = 3


def mul_schoolbook(a: List[int], b: List[int]) -> List[int]:
    if not a or not b:
        return []
    out = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        if ai == 0:
            continue
        for j, bj in enumerate(b):
            out[i + j] += ai * bj
    return out


def mul_karatsuba(a: List[int], b: List[int], leaf: int = 32) -> List[int]:
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return []
    if min(n, m) <= leaf:
        return mul_schoolbook(a, b)
    k = max(n, m)
    half = k // 2
    a0, a1 = a[:half], a[half:]
    b0, b1 = b[:half], b[half:]
    z0 = mul_karatsuba(a0, b0, leaf)
    z2 = mul_karatsuba(a1, b1, leaf)
    sa = [(a0[i] if i < len(a0) else 0) + (a1[i] if i < len(a1) else 0) for i in range(max(len(a0), len(a1)))]
    sb = [(b0[i] if i < len(b0) else 0) + (b1[i] if i < len(b1) else 0) for i in range(max(len(b0), len(b1)))]
    z1 = mul_karatsuba(sa, sb, leaf)
    out = [0] * (n + m - 1)
    for i, v in enumerate(z0):
        out[i] += v
    for i, v in enumerate(z2):
        if i + 2 * half < len(out):
            out[i + 2 * half] += v
    for i in range(len(z1)):
        v = z1[i] - (z0[i] if i < len(z0) else 0) - (z2[i] if i < len(z2) else 0)
        if i + half < len(out):
            out[i + half] += v
    return out


def _fft_iterative(a: List[complex], invert: bool) -> None:
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    sign = -1.0 if invert else 1.0
    length = 2
    while length <= n:
        half = length >> 1
        step = sign * 2.0 * math.pi / length
        twiddles = [complex(math.cos(step * k), math.sin(step * k)) for k in range(half)]
        for i in range(0, n, length):
            for k in range(half):
                u = a[i + k]
                v = a[i + k + half] * twiddles[k]
                a[i + k] = u + v
                a[i + k + half] = u - v
        length <<= 1
    if invert:
        inv_n = 1.0 / n
        for i in range(n):
            a[i] *= inv_n


def mul_fft(a: List[int], b: List[int]) -> List[int]:
    if not a or not b:
        return []
    need = len(a) + len(b) - 1
    size = 1 << (need - 1).bit_length()
    fa = [complex(x, 0.0) for x in a] + [0j] * (size - len(a))
    fb = [complex(x, 0.0) for x in b] + [0j] * (size - len(b))
    _fft_iterative(fa, False)
    _fft_iterative(fb, False)
    for i in range(size):
        fa[i] *= fb[i]
    _fft_iterative(fa, True)
    return [int(round(fa[i].real)) for i in range(need)]


def _ntt_iterative(a: List[int], invert: bool, mod: int = NTT_MOD, root: int = NTT_ROOT) -> None:
    n = len(a)
    if n > 1 and (mod - 1) % n != 0:
        raise ValueError(f"Modulus {mod} does not support NTT of length {n} ((mod-1) % n != 0)")
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        wlen = pow(root, (mod - 1) // length, mod)
        if invert:
            wlen = pow(wlen, mod - 2, mod)
        half = length >> 1
        twiddles = [1] * half
        for k in range(1, half):
            twiddles[k] = (twiddles[k - 1] * wlen) % mod
        for i in range(0, n, length):
            for k in range(half):
                u = a[i + k]
                v = (a[i + k + half] * twiddles[k]) % mod
                a[i + k] = (u + v) % mod
                a[i + k + half] = (u - v) % mod
        length <<= 1
    if invert:
        inv_n = pow(n, mod - 2, mod)
        for i in range(n):
            a[i] = (a[i] * inv_n) % mod


def mul_ntt(a: List[int], b: List[int], mod: int = NTT_MOD, root: int = NTT_ROOT) -> List[int]:
    if not a or not b:
        return []
    need = len(a) + len(b) - 1
    size = 1 << (need - 1).bit_length()
    if size > 1 and (mod - 1) % size != 0:
        raise ValueError(f"Modulus {mod} is not NTT-friendly for transform size {size}")
    fa = [x % mod for x in a] + [0] * (size - len(a))
    fb = [x % mod for x in b] + [0] * (size - len(b))
    _ntt_iterative(fa, False, mod, root)
    _ntt_iterative(fb, False, mod, root)
    for i in range(size):
        fa[i] = (fa[i] * fb[i]) % mod
    _ntt_iterative(fa, True, mod, root)
    return fa[:need]
