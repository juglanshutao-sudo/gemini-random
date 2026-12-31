"""Primality tests: 6k+/-1 Trial Division, Fermat, Deterministic 64-bit Miller-Rabin, and Baillie-PSW."""
from __future__ import annotations

import math
from typing import Tuple


def _validate_n(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")


def is_prime_trial(n: int) -> Tuple[bool, int]:
    """Deterministic 6k+/-1 wheel trial division. Returns (is_prime, div_ops)."""
    _validate_n(n)
    if n < 2:
        return False, 0
    if n in (2, 3):
        return True, 0
    if n % 2 == 0 or n % 3 == 0:
        return False, 1
    limit = math.isqrt(n)
    i = 5
    ops = 1
    while i <= limit:
        ops += 2
        if n % i == 0 or n % (i + 2) == 0:
            return False, ops
        i += 6
    return True, ops


def is_prime_fermat(n: int, bases: tuple[int, ...] = (2, 3, 5)) -> Tuple[bool, int]:
    """Fermat primality test with fixed small bases (vulnerable to Carmichael numbers).
    Returns (probable_prime, modexp_ops).
    """
    _validate_n(n)
    if not bases or any(isinstance(b, bool) or not isinstance(b, int) or b < 2 for b in bases):
        raise ValueError("bases must be a non-empty sequence of integers >= 2")
    if n < 2:
        return False, 0
    if n in (2, 3, 5):
        return True, 0
    if n % 2 == 0:
        return False, 0
    ops = 0
    for a in bases:
        if a >= n:
            continue
        if math.gcd(a, n) != 1:
            return False, ops
        ops += 1
        if pow(a, n - 1, n) != 1:
            return False, ops
    return True, ops


# Deterministic witnesses for all n < 2^64 (Sorenson & Webster / Sinclair)
_MR64_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


def _miller_rabin_witness(n: int, a: int, d: int, s: int) -> bool:
    """Return True if n passes strong probable prime test for base a."""
    x = pow(a, d, n)
    if x == 1 or x == n - 1:
        return True
    for _ in range(s - 1):
        x = (x * x) % n
        if x == n - 1:
            return True
    return False


def is_prime_miller_rabin(n: int) -> Tuple[bool, int]:
    """Deterministic Miller-Rabin for all 64-bit integers. Returns (is_prime, rounds)."""
    _validate_n(n)
    if n < 2:
        return False, 0
    for p in _MR64_BASES:
        if n == p:
            return True, 0
        if n % p == 0:
            return False, 0
    d = n - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    rounds = 0
    for a in _MR64_BASES:
        if a >= n:
            break
        rounds += 1
        if not _miller_rabin_witness(n, a, d, s):
            return False, rounds
    return True, rounds


def _jacobi(a: int, n: int) -> int:
    a %= n
    result = 1
    while a != 0:
        while (a & 1) == 0:
            a >>= 1
            r = n & 7
            if r == 3 or r == 5:
                result = -result
        a, n = n, a
        if (a & 3) == 3 and (n & 3) == 3:
            result = -result
        a %= n
    return result if n == 1 else 0


def _strong_lucas_prp(n: int) -> bool:
    """Selfridge Method A strong Lucas probable prime test."""
    # Reject perfect squares first
    r = math.isqrt(n)
    if r * r == n:
        return False
    d = 5
    sign = 1
    while True:
        cand = d * sign
        g = math.gcd(abs(cand), n)
        if 1 < g < n:
            return False
        if _jacobi(cand, n) == -1:
            D = cand
            break
        d += 2
        sign = -sign
    P = 1
    Q = (1 - D) // 4

    # Write n + 1 = m * 2^s
    m = n + 1
    s = 0
    while (m & 1) == 0:
        m >>= 1
        s += 1

    # Compute U_m, V_m mod n via binary ladder
    U = 1
    V = P % n
    Qk = Q % n
    inv2 = (n + 1) // 2
    for bit in bin(m)[3:]:
        U = (U * V) % n
        V = (V * V - 2 * Qk) % n
        Qk = (Qk * Qk) % n
        if bit == "1":
            U_next = (P * U + V) * inv2 % n
            V_next = (D * U + P * V) * inv2 % n
            U, V = U_next, V_next
            Qk = (Qk * Q) % n

    if U == 0 or V == 0:
        return True
    for _ in range(s - 1):
        V = (V * V - 2 * Qk) % n
        Qk = (Qk * Qk) % n
        if V == 0:
            return True
    return False


def is_prime_baillie_psw(n: int) -> Tuple[bool, int]:
    """Baillie-PSW primality test (small-prime trial + base-2 strong PRP + strong Lucas PRP).
    Known to have zero counterexamples below 2^64. Returns (is_prime, stages).
    """
    _validate_n(n)
    if n < 2:
        return False, 0
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47)
    for p in small:
        if n == p:
            return True, 0
        if n % p == 0:
            return False, 0
    d = n - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    if not _miller_rabin_witness(n, 2, d, s):
        return False, 1
    return _strong_lucas_prp(n), 2


TESTERS = {
    "Trial 6k+/-1": is_prime_trial,
    "Fermat (bases 2,3,5)": is_prime_fermat,
    "Det. Miller-Rabin (64b)": is_prime_miller_rabin,
    "Baillie-PSW": is_prime_baillie_psw,
}
