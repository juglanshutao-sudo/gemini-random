"""Modular square root solvers (x^2 == a mod p) for odd prime p (V2).

Supports `validate=False` fast-kernel mode for fair benchmark measurement without
Miller-Rabin primality overhead inside timed loops, while defaulting to `validate=True`.
"""
from __future__ import annotations

import random
from typing import Optional, Tuple


def is_probable_prime(n: int) -> bool:
    """Deterministic Miller-Rabin for n < 3.317e24 (first 12 prime bases); probable prime above."""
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
    for a in small:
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
    if p < 3 or (p & 1) == 0:
        raise ValueError("p must be an odd integer >= 3")
    a %= p
    if a == 0:
        return 0
    ls = pow(a, (p - 1) >> 1, p)
    return -1 if ls == p - 1 else ls


def _prepare(a: int, p: int, validate: bool) -> Optional[int]:
    if validate:
        if p < 3 or (p & 1) == 0 or not is_probable_prime(p):
            raise ValueError("p must be an odd prime")
        a %= p
        if a == 0:
            return 0
        if legendre_symbol(a, p) != 1:
            return None
        return a
    a %= p
    return a


def modsqrt_fast_3mod4(a: int, p: int, validate: bool = True) -> Optional[int]:
    if p % 4 != 3:
        raise ValueError("fast_3mod4 requires p == 3 (mod 4)")
    v = _prepare(a, p, validate)
    if v is None or v == 0:
        return v
    r = pow(v, (p + 1) >> 2, p)
    return min(r, p - r)


def modsqrt_tonelli_shanks(a: int, p: int, validate: bool = True) -> Optional[int]:
    v = _prepare(a, p, validate)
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
            if i >= m:
                raise RuntimeError("Tonelli-Shanks failed to converge (non-prime or non-residue)")
        b = pow(c, 1 << (m - i - 1), p)
        m = i
        c = (b * b) % p
        t = (t * c) % p
        r = (r * b) % p
    return min(r, p - r)


def modsqrt_cipolla(a: int, p: int, validate: bool = True) -> Optional[int]:
    v = _prepare(a, p, validate)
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


def modsqrt_cantor_zassenhaus(
    a: int,
    p: int,
    rng: Optional[random.Random] = None,
    validate: bool = True,
    max_trials: int = 128,
) -> Optional[int]:
    v = _prepare(a, p, validate)
    if v is None or v == 0:
        return v
    gen = rng if rng is not None else random.Random(42)
    exp = (p - 1) >> 1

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

    for _ in range(max_trials):
        delta = gen.randrange(1, p)
        c0, c1 = poly_pow((delta, 1), exp)
        c0 = (c0 - 1) % p
        if c1 != 0:
            r = (-c0 * pow(c1, -1, p)) % p
            if (r * r) % p == v:
                return min(r, p - r)
    raise RuntimeError("Cantor-Zassenhaus exceeded max_trials")
