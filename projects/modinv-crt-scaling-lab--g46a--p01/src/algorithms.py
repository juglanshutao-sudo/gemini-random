"""Modular Inverse & Chinese Remainder Theorem algorithms.

Implements:
1. Extended Euclidean Algorithm (iterative)
2. Binary Extended GCD (Stein's algorithm; delegates even moduli to Extended GCD)
3. Fermat's Little Theorem via modular exponentiation pow(a, p - 2, p) (prime p only)
4. Montgomery's Trick Batch Inversion (1 inverse + 3(k-1) multiplications)
5. Chinese Remainder Theorem (CRT) incremental reconstruction
"""

from __future__ import annotations

import math
from typing import Sequence


def _validate_int(x: int, name: str) -> int:
    if isinstance(x, bool) or not isinstance(x, int):
        raise TypeError(f"{name} must be an int")
    return x


def _validate_mod(m: int) -> int:
    _validate_int(m, "modulus")
    if m <= 1:
        raise ValueError("Modulus must be > 1")
    return m


def _is_probable_prime(n: int) -> bool:
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def modinv_ext_gcd(a: int, m: int) -> int:
    _validate_int(a, "a")
    _validate_mod(m)
    a %= m
    old_r, r = a, m
    old_s, s = 1, 0
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    if old_r != 1:
        raise ValueError("Modular inverse does not exist (gcd != 1)")
    return old_s % m


def modinv_binary_egcd(a: int, m: int) -> int:
    """Binary Extended GCD for odd modulus m (falls back to modinv_ext_gcd for even m)."""
    _validate_int(a, "a")
    _validate_mod(m)
    if (m & 1) == 0:
        return modinv_ext_gcd(a, m)
    u = a % m
    if u == 0:
        raise ValueError("Modular inverse does not exist (a == 0 mod m)")
    v = m
    x1, x2 = 1, 0
    while u != 1 and v != 1:
        while (u & 1) == 0:
            u >>= 1
            if (x1 & 1) == 0:
                x1 >>= 1
            else:
                x1 = (x1 + m) >> 1
        while (v & 1) == 0:
            v >>= 1
            if (x2 & 1) == 0:
                x2 >>= 1
            else:
                x2 = (x2 + m) >> 1
        if u >= v:
            u -= v
            x1 -= x2
        else:
            v -= u
            x2 -= x1
    if u == 1:
        return x1 % m
    if v == 1:
        return x2 % m
    raise ValueError("Modular inverse does not exist (gcd != 1)")


def modinv_fermat_prime(a: int, p: int) -> int:
    """Fermat's Little Theorem modular inverse for prime modulus p."""
    _validate_int(a, "a")
    _validate_mod(p)
    if not _is_probable_prime(p):
        raise ValueError("Fermat modular inverse requires a prime modulus")
    a %= p
    if a == 0:
        raise ValueError("Modular inverse does not exist for 0")
    res = pow(a, p - 2, p)
    if (a * res) % p != 1:
        raise ValueError("Modular inverse verification failed")
    return res


def modinv_montgomery_batch(values: Sequence[int], m: int) -> list[int]:
    """Montgomery's trick: invert k numbers modulo m using 1 inversion + 3(k-1) multiplications."""
    _validate_mod(m)
    n = len(values)
    if n == 0:
        return []
    norm = [_validate_int(v, "value") % m for v in values]
    prefix = [0] * n
    prefix[0] = norm[0]
    for i in range(1, n):
        prefix[i] = (prefix[i - 1] * norm[i]) % m
    inv_prod = modinv_ext_gcd(prefix[-1], m)
    out = [0] * n
    for i in range(n - 1, 0, -1):
        out[i] = (inv_prod * prefix[i - 1]) % m
        inv_prod = (inv_prod * norm[i]) % m
    out[0] = inv_prod
    return out


def crt_combine(remainders: Sequence[int], moduli: Sequence[int]) -> tuple[int, int]:
    """Combine congruences x = r_i (mod m_i) for pairwise-coprime moduli m_i > 1."""
    if not remainders or len(remainders) != len(moduli):
        raise ValueError("remainders and moduli must be non-empty and of equal length")
    for r in remainders:
        _validate_int(r, "remainder")
    for mi in moduli:
        _validate_mod(mi)
    x = remainders[0] % moduli[0]
    m = moduli[0]
    for r, mi in zip(remainders[1:], moduli[1:]):
        inv = modinv_ext_gcd(m, mi)
        k = ((r - x) * inv) % mi
        x = x + m * k
        m *= mi
    return x % m, m
