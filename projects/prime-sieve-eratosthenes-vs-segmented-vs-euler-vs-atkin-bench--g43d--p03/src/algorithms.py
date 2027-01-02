"""Pure-Python Prime Sieves: Classic Eratosthenes, Segmented Eratosthenes, Euler Linear Sieve, and Sieve of Atkin."""
from __future__ import annotations

import math
from typing import List, Tuple


def _validate_limit(n: int) -> None:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("limit n must be an integer")
    if n < 0:
        raise ValueError("limit n must be non-negative")


def sieve_eratosthenes(n: int) -> Tuple[List[int], int]:
    """Classic odd-only Sieve of Eratosthenes in pure Python loop.
    Returns (primes <= n, marking_ops).
    """
    _validate_limit(n)
    if n < 2:
        return [], 0
    if n == 2:
        return [2], 0

    half = (n - 1) // 2  # represents odd numbers 3, 5, ..., 2*half+1
    is_prime = bytearray(b"\x01") * (half + 1)
    is_prime[0] = 0
    limit = math.isqrt(n)
    ops = 0
    for i in range(1, (limit - 1) // 2 + 1):
        if is_prime[i]:
            p = 2 * i + 1
            start = (p * p - 1) // 2
            for j in range(start, half + 1, p):
                is_prime[j] = 0
                ops += 1
    primes = [2] + [2 * i + 1 for i in range(1, half + 1) if is_prime[i]]
    return primes, ops


def sieve_segmented(n: int, segment_size: int = 32768) -> Tuple[List[int], int]:
    """Segmented Sieve of Eratosthenes over fixed cache-friendly blocks.
    Returns (primes <= n, marking_ops).
    """
    _validate_limit(n)
    if isinstance(segment_size, bool) or not isinstance(segment_size, int):
        raise TypeError("segment_size must be an integer")
    if segment_size < 1:
        raise ValueError("segment_size must be >= 1")
    if n < 2:
        return [], 0
    if n < 4:
        return [p for p in (2, 3) if p <= n], 0
    limit = math.isqrt(n)
    base_primes, ops = sieve_eratosthenes(limit)
    primes = list(base_primes)
    odd_bases = [p for p in base_primes if p > 2]

    low = limit + 1
    while low <= n:
        high = min(low + segment_size - 1, n)
        size = high - low + 1
        mark = bytearray(b"\x01") * size
        for p in odd_bases:
            start = max(p * p, ((low + p - 1) // p) * p)
            if start % 2 == 0:
                start += p
            step = 2 * p
            for m in range(start, high + 1, step):
                mark[m - low] = 0
                ops += 1
        start_odd = low if (low % 2 == 1) else (low + 1)
        for val in range(start_odd, high + 1, 2):
            if mark[val - low]:
                primes.append(val)
        low = high + 1
    return primes, ops


def sieve_euler_linear(n: int) -> Tuple[List[int], int]:
    """Euler's Linear Sieve (each composite marked exactly once via smallest prime factor).
    Returns (primes <= n, marking_ops).
    """
    _validate_limit(n)
    if n < 2:
        return [], 0
    is_comp = bytearray(n + 1)
    primes: List[int] = []
    ops = 0
    for i in range(2, n + 1):
        if not is_comp[i]:
            primes.append(i)
        for p in primes:
            ip = i * p
            if ip > n:
                break
            is_comp[ip] = 1
            ops += 1
            if i % p == 0:
                break
    return primes, ops


def sieve_atkin(n: int) -> Tuple[List[int], int]:
    """Sieve of Atkin using mod-12 binary quadratic forms.
    Returns (primes <= n, toggle_and_mark_ops).
    """
    _validate_limit(n)
    if n < 2:
        return [], 0
    if n == 2:
        return [2], 0
    if n < 5:
        return [2, 3], 0

    is_prime = bytearray(n + 1)
    limit = math.isqrt(n)
    ops = 0

    for x in range(1, limit + 1):
        xx = x * x
        four_xx = 4 * xx
        three_xx = 3 * xx
        for y in range(1, limit + 1):
            yy = y * y
            m = four_xx + yy
            if m <= n and (m % 12 == 1 or m % 12 == 5):
                is_prime[m] ^= 1
                ops += 1
            m = three_xx + yy
            if m <= n and m % 12 == 7:
                is_prime[m] ^= 1
                ops += 1
            if x > y:
                m = three_xx - yy
                if m <= n and m % 12 == 11:
                    is_prime[m] ^= 1
                    ops += 1

    for r in range(5, limit + 1):
        if is_prime[r]:
            r2 = r * r
            for k in range(r2, n + 1, r2):
                is_prime[k] = 0
                ops += 1

    primes = [2, 3] + [i for i in range(5, n + 1) if is_prime[i]]
    return primes, ops


SIEVES = {
    "Eratosthenes (Odd)": sieve_eratosthenes,
    "Segmented Eratosthenes": sieve_segmented,
    "Euler Linear Sieve": sieve_euler_linear,
    "Sieve of Atkin": sieve_atkin,
}
