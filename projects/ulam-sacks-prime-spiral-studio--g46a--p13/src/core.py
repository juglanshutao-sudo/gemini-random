"""Ulam Square Prime Spiral, Sacks Archimedean Spiral & Euler Prime Polynomial Core."""

from __future__ import annotations

import math
from typing import List, Tuple


def sieve_primes(limit: int) -> bytearray:
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 2:
        return bytearray(max(0, int(limit) + 1)) if isinstance(limit, int) and not isinstance(limit, bool) else bytearray()
    is_p = bytearray(b"\x01") * (limit + 1)
    is_p[0] = 0
    is_p[1] = 0
    for i in range(2, int(math.isqrt(limit)) + 1):
        if is_p[i]:
            is_p[i * i : limit + 1 : i] = bytearray(len(range(i * i, limit + 1, i)))
    return is_p


def ulam_coord(n: int) -> Tuple[int, int]:
    """Closed-form O(1) exact integer coordinate of integer n >= 1 on the Ulam spiral."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("n must be an integer >= 1")
    if n == 1:
        return (0, 0)
    k = (math.isqrt(n - 1) + 1) // 2
    t = 2 * k + 1
    m = t * t
    t -= 1
    if n >= m - t:
        return (k - (m - n), -k)
    m -= t
    if n >= m - t:
        return (-k, -k + (m - n))
    m -= t
    if n >= m - t:
        return (-k + (m - n), k)
    return (k, k - (m - n - t))


def sacks_coord(n: int) -> Tuple[float, float]:
    """Sacks Archimedean spiral: r = sqrt(n), theta = 2*pi*sqrt(n)."""
    if n < 0:
        raise ValueError("n must be >= 0")
    r = math.sqrt(n)
    theta = 2.0 * math.pi * r
    return (r * math.cos(theta), r * math.sin(theta))


def euler_quadratic_prime_ratio(max_n: int = 40) -> float:
    vals = [n * n + n + 41 for n in range(max_n)]
    mx = max(vals) if vals else 2
    sieve = sieve_primes(mx)
    hits = sum(1 for v in vals if sieve[v])
    return hits / len(vals) if vals else 0.0
