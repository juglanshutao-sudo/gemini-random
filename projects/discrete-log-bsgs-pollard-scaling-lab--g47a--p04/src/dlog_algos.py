"""Discrete Logarithm (g^x == h mod p) algorithm suite (P04 V2).

Includes consistent input validation, exact subgroup-order reduction in Pohlig-Hellman
(fixing non-primitive-root order multiples), optional precomputed factorization, and
bounded-d restart guard in Pollard's Rho.
"""
from __future__ import annotations

import math
from typing import Dict, Optional, Tuple


def factor_int(n: int) -> Dict[int, int]:
    if n <= 0:
        raise ValueError("n must be positive")
    factors: Dict[int, int] = {}
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors[d] = factors.get(d, 0) + 1
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        factors[n] = factors.get(n, 0) + 1
    return factors


def _validate_dlog_inputs(g: int, h: int, p: int, order: int) -> Tuple[int, int]:
    if p <= 1:
        raise ValueError("Modulus p must be > 1")
    if order <= 0:
        raise ValueError("Subgroup order must be positive")
    g %= p
    h %= p
    if math.gcd(g, p) != 1:
        raise ValueError("Generator g must be coprime to modulus p")
    return g, h


def dlog_brute(g: int, h: int, p: int, order: int) -> Optional[int]:
    g, h = _validate_dlog_inputs(g, h, p, order)
    cur = 1
    for x in range(order):
        if cur == h:
            return x
        cur = (cur * g) % p
    return None


def dlog_bsgs(g: int, h: int, p: int, order: int) -> Optional[int]:
    g, h = _validate_dlog_inputs(g, h, p, order)
    m = math.isqrt(order) + 1
    table: Dict[int, int] = {}
    cur = 1
    for j in range(m):
        if cur not in table:
            table[cur] = j
        cur = (cur * g) % p
    g_inv_m = pow(pow(g, -1, p), m, p)
    gamma = h
    for i in range(m + 1):
        if gamma in table:
            x = i * m + table[gamma]
            if x < order and pow(g, x, p) == h:
                return x
        gamma = (gamma * g_inv_m) % p
    return None


def dlog_pollard_rho(g: int, h: int, p: int, order: int, max_restarts: int = 16) -> Optional[int]:
    g, h = _validate_dlog_inputs(g, h, p, order)
    if h == 1:
        return 0
    max_d = max(64, math.isqrt(order))

    def step(x: int, a: int, b: int) -> Tuple[int, int, int]:
        r = x % 3
        if r == 0:
            return (x * x) % p, (2 * a) % order, (2 * b) % order
        if r == 1:
            return (x * g) % p, (a + 1) % order, b
        return (x * h) % p, a, (b + 1) % order

    for attempt in range(max_restarts):
        a0 = attempt % order
        b0 = (attempt * 7 + 1) % order if attempt > 0 else 0
        x0 = (pow(g, a0, p) * pow(h, b0, p)) % p
        x1, a1, b1 = x0, a0, b0
        x2, a2, b2 = x0, a0, b0

        limit = max(64, 20 * math.isqrt(order))
        for _ in range(limit):
            x1, a1, b1 = step(x1, a1, b1)
            x2, a2, b2 = step(*step(x2, a2, b2))
            if x1 == x2:
                num = (a1 - a2) % order
                den = (b2 - b1) % order
                if den == 0:
                    break
                d = math.gcd(den, order)
                if d > max_d or num % d != 0:
                    break
                sub_order = order // d
                x_base = ((num // d) * pow(den // d, -1, sub_order)) % sub_order
                for k in range(d):
                    cand = x_base + k * sub_order
                    if pow(g, cand, p) == h:
                        return cand
                break
    return None


def _crt_pair(a1: int, m1: int, a2: int, m2: int) -> Tuple[int, int]:
    inv = pow(m1, -1, m2)
    k = ((a2 - a1) * inv) % m2
    return a1 + m1 * k, m1 * m2


def dlog_pohlig_hellman(
    g: int,
    h: int,
    p: int,
    order: int,
    factors: Optional[Dict[int, int]] = None,
) -> Optional[int]:
    """Pohlig-Hellman reduction with exact subgroup-order reduction and optional precomputed factors."""
    g, h = _validate_dlog_inputs(g, h, p, order)
    if h == 1:
        return 0
    facs = dict(factors) if factors is not None else factor_int(order)

    # Reduce `order` to the exact multiplicative order of g mod p
    exact_order = order
    for q in list(facs.keys()):
        while facs.get(q, 0) > 0 and pow(g, exact_order // q, p) == 1:
            exact_order //= q
            facs[q] -= 1
            if facs[q] == 0:
                del facs[q]

    rem = 0
    mod = 1
    for q, e in facs.items():
        qe = q ** e
        g_i = pow(g, exact_order // qe, p)
        h_i = pow(h, exact_order // qe, p)
        gamma = pow(g_i, q ** (e - 1), p)
        g_i_inv = pow(g_i, -1, p)

        xk = 0
        q_pow = 1
        for k in range(e):
            hk = pow((h_i * pow(g_i_inv, xk, p)) % p, q ** (e - 1 - k), p)
            dk = dlog_bsgs(gamma, hk, p, q)
            if dk is None:
                return None
            xk += dk * q_pow
            q_pow *= q

        if mod == 1:
            rem, mod = xk, qe
        else:
            rem, mod = _crt_pair(rem, mod, xk, qe)

    return rem if pow(g, rem, p) == h else None
