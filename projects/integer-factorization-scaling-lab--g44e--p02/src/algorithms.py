"""V2 Integer factorization: Trial 6k+-1, Fermat, Pollard's Rho (Floyd), and Pollard's Rho (Brent Batched)."""
from __future__ import annotations

import math


def _validate_n(n: int) -> int:
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(f"n must be an int, got {type(n).__name__}")
    if n < 2:
        raise ValueError("n must be >= 2")
    return n


def is_probable_prime(n: int) -> bool:
    """Deterministic Miller-Rabin primality test for all 64-bit integers (probabilistic for n >= 2^64)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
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
    for a in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if a % n == 0:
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


def factor_trial_6k(n: int, skip_primality_check: bool = False) -> tuple[int, int]:
    """Return a non-trivial factor pair (p, q) using 6k+-1 wheel trial division, or (n, 1) if prime."""
    n = _validate_n(n)
    if n % 2 == 0:
        return (2, n // 2) if n > 2 else (2, 1)
    if n % 3 == 0:
        return (3, n // 3) if n > 3 else (3, 1)
    limit = math.isqrt(n)
    i = 5
    while i <= limit:
        if n % i == 0:
            return (i, n // i)
        if n % (i + 2) == 0:
            return (i + 2, n // (i + 2))
        i += 6
    return (n, 1)


def factor_fermat(n: int, max_steps: int = 2_000_000, skip_primality_check: bool = False) -> tuple[int, int]:
    """Fermat's difference-of-squares factorization; raises RuntimeError if max_steps exhausted on composite."""
    n = _validate_n(n)
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
        raise ValueError("max_steps must be an int >= 1")
    if n % 2 == 0:
        return (2, n // 2) if n > 2 else (2, 1)
    if not skip_primality_check and is_probable_prime(n):
        return (n, 1)
    a = math.isqrt(n)
    if a * a == n:
        return (a, a)
    a += 1
    b2 = a * a - n
    for _ in range(max_steps):
        b = math.isqrt(b2)
        if b * b == b2:
            p, q = a - b, a + b
            if p > 1 and q > 1:
                return (p, q)
        b2 += 2 * a + 1
        a += 1
    raise RuntimeError(f"factor_fermat exceeded max_steps={max_steps} for composite n={n}")


def factor_pollard_floyd(n: int, skip_primality_check: bool = False) -> tuple[int, int]:
    """Pollard's Rho with Floyd's cycle-finding (1 GCD per step)."""
    n = _validate_n(n)
    if n % 2 == 0:
        return (2, n // 2) if n > 2 else (2, 1)
    if not skip_primality_check and is_probable_prime(n):
        return (n, 1)
    for c in range(1, 64):
        x = 2
        y = 2
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
        if 1 < d < n:
            return (d, n // d) if d <= n // d else (n // d, d)
    return factor_trial_6k(n)


def factor_pollard_brent(n: int, batch_size: int = 128, skip_primality_check: bool = False) -> tuple[int, int]:
    """Pollard's Rho with Brent's cycle-finding and batched GCD accumulation."""
    n = _validate_n(n)
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size must be an int >= 1")
    if n % 2 == 0:
        return (2, n // 2) if n > 2 else (2, 1)
    if not skip_primality_check and is_probable_prime(n):
        return (n, 1)
    for c in range(1, 64):
        y = 2
        r = 1
        q = 1
        g = 1
        ys = y
        x = y
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                step = min(batch_size, r - k)
                for _ in range(step):
                    y = (y * y + c) % n
                    q = (q * abs(x - y)) % n
                g = math.gcd(q, n)
                k += step
            r <<= 1
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = math.gcd(abs(x - ys), n)
        if 1 < g < n:
            return (g, n // g) if g <= n // g else (n // g, g)
    return factor_trial_6k(n)
