"""Wythoff's Game: Golden-ratio Beatty P-positions vs DP Sprague-Grundy table and optimal AI."""
from __future__ import annotations

import math

PHI = (1.0 + math.sqrt(5.0)) / 2.0


def _validate_nonneg_int(v: int, name: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"{name} must be an int")
    if v < 0:
        raise ValueError(f"{name} must be >= 0")
    return v


def beatty_cold_positions(max_k: int) -> set[tuple[int, int]]:
    """Generate cold (P-position) pairs (floor(k*phi), floor(k*phi^2)) for k=0..max_k."""
    max_k = _validate_nonneg_int(max_k, "max_k")
    out: set[tuple[int, int]] = set()
    for k in range(max_k + 1):
        a = (k + math.isqrt(5 * k * k)) // 2
        b = a + k
        out.add((a, b))
        out.add((b, a))
    return out


def is_cold_position(a: int, b: int) -> bool:
    """O(1) exact Beatty-sequence check for Wythoff cold (losing) position."""
    a = _validate_nonneg_int(a, "a")
    b = _validate_nonneg_int(b, "b")
    lo, hi = (a, b) if a <= b else (b, a)
    k = hi - lo
    return lo == (k + math.isqrt(5 * k * k)) // 2


def sprague_grundy_table(limit: int) -> list[list[int]]:
    """Compute exact (limit+1) x (limit+1) Sprague-Grundy nimber table via mex DP."""
    limit = _validate_nonneg_int(limit, "limit")
    g = [[0] * (limit + 1) for _ in range(limit + 1)]
    for i in range(limit + 1):
        for j in range(limit + 1):
            seen = set()
            for k in range(i):
                seen.add(g[k][j])
            for k in range(j):
                seen.add(g[i][k])
            for d in range(1, min(i, j) + 1):
                seen.add(g[i - d][j - d])
            mex = 0
            while mex in seen:
                mex += 1
            g[i][j] = mex
    return g


def optimal_move(a: int, b: int) -> tuple[int, int] | None:
    """Return a winning move (new_a, new_b) to a P-position, or None if (a, b) is already a P-position."""
    a = _validate_nonneg_int(a, "a")
    b = _validate_nonneg_int(b, "b")
    if is_cold_position(a, b):
        return None
    # Try moving along pile a
    for na in range(a):
        if is_cold_position(na, b):
            return (na, b)
    # Try moving along pile b
    for nb in range(b):
        if is_cold_position(a, nb):
            return (a, nb)
    # Try diagonal move
    for d in range(1, min(a, b) + 1):
        if is_cold_position(a - d, b - d):
            return (a - d, b - d)
    return None
