"""Pure-Python GCD algorithms: Euclidean Modulo, Binary (Stein), Lehmer Big-Int, and Extended Euclidean."""
from __future__ import annotations


def _validate_int(x: int, name: str) -> int:
    if isinstance(x, bool) or not isinstance(x, int):
        raise TypeError(f"{name} must be an int, got {type(x).__name__}")
    return abs(x)


def gcd_euclidean(a: int, b: int) -> int:
    """Classical iterative Euclidean algorithm using modulo division."""
    a = _validate_int(a, "a")
    b = _validate_int(b, "b")
    while b:
        a, b = b, a % b
    return a


def gcd_binary_stein(a: int, b: int) -> int:
    """Binary GCD (Stein's algorithm) using only shifts and subtraction."""
    a = _validate_int(a, "a")
    b = _validate_int(b, "b")
    if a == 0:
        return b
    if b == 0:
        return a
    tz_a = (a & -a).bit_length() - 1
    tz_b = (b & -b).bit_length() - 1
    shift = tz_a if tz_a < tz_b else tz_b
    a >>= tz_a
    b >>= tz_b
    while a != b:
        if a > b:
            a -= b
            a >>= (a & -a).bit_length() - 1
        else:
            b -= a
            b >>= (b & -b).bit_length() - 1
    return a << shift


def gcd_lehmer(a: int, b: int, word_bits: int = 30) -> int:
    """Lehmer's multi-precision GCD reducing big-int steps to single-word quotient matrices."""
    if isinstance(word_bits, bool) or not isinstance(word_bits, int) or word_bits < 8:
        raise ValueError("word_bits must be an int >= 8")
    a = _validate_int(a, "a")
    b = _validate_int(b, "b")
    if a < b:
        a, b = b, a
    threshold = 1 << word_bits
    while b >= threshold:
        shift = a.bit_length() - word_bits
        a_hat = a >> shift
        b_hat = b >> shift
        u0, v0, u1, v1 = 1, 0, 0, 1
        while True:
            if (b_hat + u1) == 0 or (b_hat + v1) == 0:
                break
            q1 = (a_hat + u0) // (b_hat + u1)
            q2 = (a_hat + v0) // (b_hat + v1)
            if q1 != q2:
                break
            a_hat, b_hat = b_hat, a_hat - q1 * b_hat
            u0, u1 = u1, u0 - q1 * u1
            v0, v1 = v1, v0 - q1 * v1
        if v0 == 0:
            a, b = b, a % b
        else:
            a, b = u0 * a + v0 * b, u1 * a + v1 * b
            if a < 0:
                a = -a
            if b < 0:
                b = -b
            if a < b:
                a, b = b, a
    while b:
        a, b = b, a % b
    return a


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    """Iterative Extended Euclidean Algorithm returning (g, x, y) with a*x + b*y == g >= 0."""
    if isinstance(a, bool) or not isinstance(a, int):
        raise TypeError("a must be an int")
    if isinstance(b, bool) or not isinstance(b, int):
        raise TypeError("b must be an int")
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    if old_r < 0:
        old_r, old_s, old_t = -old_r, -old_s, -old_t
    return old_r, old_s, old_t


def gcd_extended_only(a: int, b: int) -> int:
    """Wrapper returning gcd via extended_gcd for direct benchmark comparison."""
    return extended_gcd(a, b)[0]
