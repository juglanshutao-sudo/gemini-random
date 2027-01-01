"""Four Modular Inverse algorithms: Extended Euclidean, Binary Extended GCD, Fermat Power, Montgomery Batch Inversion."""

from __future__ import annotations

from typing import List, Sequence


def _validate_mod(m: int) -> None:
    if isinstance(m, bool) or not isinstance(m, int) or m <= 1:
        raise ValueError("Modulus m must be an integer > 1")


def modinv_ext_gcd(a: int, m: int) -> int:
    """Iterative Extended Euclidean Algorithm."""
    _validate_mod(m)
    a %= m
    if a == 0:
        raise ValueError("Modular inverse does not exist for 0")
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
    """Binary Extended GCD modular inverse (requires odd modulus m)."""
    _validate_mod(m)
    if m % 2 == 0:
        return modinv_ext_gcd(a, m)
    a %= m
    if a == 0:
        raise ValueError("Modular inverse does not exist for 0")
    u, v = a, m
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
        if u == 0 or v == 0:
            raise ValueError("Modular inverse does not exist (gcd != 1)")
    res = x1 if u == 1 else x2
    return res % m


def modinv_fermat_prime(a: int, p: int) -> int:
    """Fermat's Little Theorem a^(p-2) mod p (valid for prime p)."""
    _validate_mod(p)
    a %= p
    if a == 0:
        raise ValueError("Modular inverse does not exist for 0")
    return pow(a, p - 2, p)


def modinv_montgomery_batch(values: Sequence[int], m: int) -> List[int]:
    """Montgomery's trick: invert k elements with 1 modular inverse + 3(k-1) multiplications."""
    _validate_mod(m)
    n = len(values)
    if n == 0:
        return []
    norm = [v % m for v in values]
    if any(v == 0 for v in norm):
        raise ValueError("Cannot invert 0 in batch")
    prefix = [0] * n
    prefix[0] = norm[0]
    for i in range(1, n):
        prefix[i] = (prefix[i - 1] * norm[i]) % m
    inv_all = modinv_ext_gcd(prefix[-1], m)
    out = [0] * n
    for i in range(n - 1, 0, -1):
        out[i] = (inv_all * prefix[i - 1]) % m
        inv_all = (inv_all * norm[i]) % m
    out[0] = inv_all
    return out


def crt_combine(remainders: Sequence[int], moduli: Sequence[int]) -> tuple[int, int]:
    """Garner/iterative Chinese Remainder Theorem for pairwise coprime moduli."""
    if not remainders or len(remainders) != len(moduli):
        raise ValueError("remainders and moduli must be non-empty and equal length")
    x = remainders[0] % moduli[0]
    m = moduli[0]
    for r, mi in zip(remainders[1:], moduli[1:]):
        inv = modinv_ext_gcd(m, mi)
        t = ((r - x) * inv) % mi
        x += m * t
        m *= mi
    return x % m, m
