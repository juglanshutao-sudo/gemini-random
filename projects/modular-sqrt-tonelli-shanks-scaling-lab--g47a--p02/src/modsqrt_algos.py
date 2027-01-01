"""Modular square root solvers (x^2 == a mod p) for odd prime p.

Implements four exact algorithms:
1. Fast Direct Formula for p == 3 (mod 4): a^((p+1)//4) mod p
2. Tonelli-Shanks (general odd prime, sensitive to 2-adic valuation v2(p-1))
3. Cipolla's Algorithm (F_{p^2} extension field, O(log p) independent of v2(p-1))
4. Cantor-Zassenhaus Probabilistic Polynomial Factoring over F_p[x]/(x^2 - a)
"""
from __future__ import annotations

import random
from typing import Optional, Tuple


def is_probable_prime(n: int) -> bool:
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
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def legendre_symbol(a: int, p: int) -> int:
    a %= p
    if a == 0:
        return 0
    ls = pow(a, (p - 1) >> 1, p)
    return -1 if ls == p - 1 else ls


def _validate_prime_and_residue(a: int, p: int) -> Optional[int]:
    if p < 3 or p % 2 == 0 or not is_probable_prime(p):
        raise ValueError("p must be an odd prime")
    a %= p
    if a == 0:
        return 0
    if legendre_symbol(a, p) != 1:
        return None
    return a


def modsqrt_fast_3mod4(a: int, p: int) -> Optional[int]:
    """Direct exponentiation for p == 3 (mod 4)."""
    if p % 4 != 3:
        raise ValueError("fast_3mod4 requires p == 3 (mod 4)")
    v = _validate_prime_and_residue(a, p)
    if v is None or v == 0:
        return v
    r = pow(v, (p + 1) >> 2, p)
    return min(r, p - r)


def modsqrt_tonelli_shanks(a: int, p: int) -> Optional[int]:
    """Tonelli-Shanks algorithm for arbitrary odd prime p."""
    v = _validate_prime_and_residue(a, p)
    if v is None or v == 0:
        return v
    if p % 4 == 3:
        r = pow(v, (p + 1) >> 2, p)
        return min(r, p - r)

    q = p - 1
    s = 0
    while (q & 1) == 0:
        q >>= 1
        s += 1

    z = 2
    while legendre_symbol(z, p) != -1:
        z += 1

    m = s
    c = pow(z, q, p)
    t = pow(v, q, p)
    r = pow(v, (q + 1) >> 1, p)

    while t != 1:
        i = 1
        t2i = (t * t) % p
        while t2i != 1:
            t2i = (t2i * t2i) % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        m = i
        c = (b * b) % p
        t = (t * c) % p
        r = (r * b) % p
    return min(r, p - r)


def modsqrt_cipolla(a: int, p: int) -> Optional[int]:
    """Cipolla's algorithm using arithmetic in F_{p^2} = F_p[sqrt(w)]."""
    v = _validate_prime_and_residue(a, p)
    if v is None or v == 0:
        return v
    t = 1
    while True:
        w = (t * t - v) % p
        if legendre_symbol(w, p) == -1:
            break
        t += 1

    def mul(u: Tuple[int, int], z: Tuple[int, int]) -> Tuple[int, int]:
        return (
            (u[0] * z[0] + u[1] * z[1] % p * w) % p,
            (u[0] * z[1] + u[1] * z[0]) % p,
        )

    res = (1, 0)
    base = (t, 1)
    exp = (p + 1) >> 1
    while exp > 0:
        if exp & 1:
            res = mul(res, base)
        base = mul(base, base)
        exp >>= 1
    r = res[0]
    return min(r, p - r)


def modsqrt_cantor_zassenhaus(a: int, p: int, seed: int = 42) -> Optional[int]:
    """Cantor-Zassenhaus equal-degree factoring of x^2 - a over F_p."""
    v = _validate_prime_and_residue(a, p)
    if v is None or v == 0:
        return v
    rng = random.Random(seed)
    exp = (p - 1) >> 1

    # Polynomials mod (x^2 - v) represented as (c0, c1) for c0 + c1*x
    def poly_mul(u: Tuple[int, int], z: Tuple[int, int]) -> Tuple[int, int]:
        return (
            (u[0] * z[0] + u[1] * z[1] % p * v) % p,
            (u[0] * z[1] + u[1] * z[0]) % p,
        )

    def poly_pow(base: Tuple[int, int], e: int) -> Tuple[int, int]:
        res = (1, 0)
        b = base
        while e > 0:
            if e & 1:
                res = poly_mul(res, b)
            b = poly_mul(b, b)
            e >>= 1
        return res

    while True:
        delta = rng.randrange(1, p)
        # Compute (x + delta)^((p-1)/2) - 1 mod (x^2 - v)
        c0, c1 = poly_pow((delta, 1), exp)
        c0 = (c0 - 1) % p
        if c1 != 0:
            # Linear factor c1*x + c0 => root is -c0 * c1^-1 mod p
            r = (-c0 * pow(c1, -1, p)) % p
            if (r * r) % p == v:
                return min(r, p - r)
