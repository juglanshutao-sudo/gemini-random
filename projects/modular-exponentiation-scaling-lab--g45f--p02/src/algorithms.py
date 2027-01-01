"""Four pure-Python Modular Exponentiation algorithms: Binary, Fixed-Window, Sliding-Window, Montgomery Ladder."""

from __future__ import annotations

MAX_WINDOW_K = 20


def _validate(base: int, exp: int, mod: int) -> None:
    if exp < 0:
        raise ValueError("Exponent must be non-negative")
    if mod <= 0:
        raise ValueError("Modulus must be positive")


def _validate_k(k: int) -> None:
    if k < 1 or k > MAX_WINDOW_K:
        raise ValueError(f"Window width k must be between 1 and {MAX_WINDOW_K}")


def modpow_binary(base: int, exp: int, mod: int) -> int:
    _validate(base, exp, mod)
    if mod == 1:
        return 0
    res = 1
    b = base % mod
    for i in range(exp.bit_length() - 1, -1, -1):
        res = (res * res) % mod
        if (exp >> i) & 1:
            res = (res * b) % mod
    return res


def modpow_fixed_window(base: int, exp: int, mod: int, k: int = 4) -> int:
    _validate(base, exp, mod)
    _validate_k(k)
    if mod == 1:
        return 0
    if exp == 0:
        return 1
    bits = exp.bit_length()
    eff_k = min(k, max(1, bits))
    b = base % mod
    table = [1] * (1 << eff_k)
    for i in range(1, 1 << eff_k):
        table[i] = (table[i - 1] * b) % mod
    mask = (1 << eff_k) - 1
    n_windows = (bits + eff_k - 1) // eff_k
    res = 1
    for w in range(n_windows - 1, -1, -1):
        for _ in range(eff_k):
            res = (res * res) % mod
        digit = (exp >> (w * eff_k)) & mask
        if digit:
            res = (res * table[digit]) % mod
    return res


def modpow_sliding_window(base: int, exp: int, mod: int, k: int = 4) -> int:
    _validate(base, exp, mod)
    _validate_k(k)
    if mod == 1:
        return 0
    if exp == 0:
        return 1
    bits = exp.bit_length()
    eff_k = min(k, max(1, bits))
    b = base % mod
    b2 = (b * b) % mod
    odd_table = {1: b}
    for i in range(3, 1 << eff_k, 2):
        odd_table[i] = (odd_table[i - 2] * b2) % mod
    res = 1
    i = bits - 1
    while i >= 0:
        if not ((exp >> i) & 1):
            res = (res * res) % mod
            i -= 1
        else:
            j = max(i - eff_k + 1, 0)
            while not ((exp >> j) & 1):
                j += 1
            for _ in range(i - j + 1):
                res = (res * res) % mod
            val = (exp >> j) & ((1 << (i - j + 1)) - 1)
            res = (res * odd_table[val]) % mod
            i = j - 1
    return res


def modpow_montgomery_ladder(base: int, exp: int, mod: int) -> int:
    """Constant-operation-count Montgomery powering ladder."""
    _validate(base, exp, mod)
    if mod == 1:
        return 0
    r0 = 1
    r1 = base % mod
    for i in range(exp.bit_length() - 1, -1, -1):
        if (exp >> i) & 1:
            r0 = (r0 * r1) % mod
            r1 = (r1 * r1) % mod
        else:
            r1 = (r0 * r1) % mod
            r0 = (r0 * r0) % mod
    return r0
