"""Exact Levenshtein edit distance & alignment: Wagner-Fischer, Rolling DP, Hirschberg, Ukkonen Banded."""

from __future__ import annotations

import numpy as np


def generate_mutated_pair(length: int, edit_rate: float = 0.05, seed: int = 0) -> tuple[str, str]:
    rng = np.random.default_rng(seed)
    alpha = list("ACGT")
    s1 = [alpha[i] for i in rng.integers(0, 4, size=length)]
    s2 = []
    for ch in s1:
        r = rng.random()
        if r < edit_rate / 3.0:
            continue  # deletion
        elif r < 2.0 * edit_rate / 3.0:
            s2.append(alpha[int(rng.integers(0, 4))])  # substitution
        elif r < edit_rate:
            s2.append(ch)
            s2.append(alpha[int(rng.integers(0, 4))])  # insertion
        else:
            s2.append(ch)
    return "".join(s1), "".join(s2)


def wagner_fischer_full(a: str, b: str) -> int:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        ai = a[i - 1]
        row = dp[i]
        prev = dp[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            row[j] = min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + cost)
    return dp[n][m]


def rolling_dp(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    m = len(b)
    prev = list(range(m + 1))
    for i, ai in enumerate(a, start=1):
        cur = [i] + [0] * m
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[m]


def _last_row(a: str, b: str) -> list[int]:
    m = len(b)
    prev = list(range(m + 1))
    for i, ai in enumerate(a, start=1):
        cur = [i] + [0] * m
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev


def hirschberg_align(a: str, b: str) -> tuple[int, str, str]:
    """Linear-space Hirschberg divide-and-conquer optimal edit alignment."""
    n, m = len(a), len(b)
    if n == 0:
        return m, "-" * m, b
    if m == 0:
        return n, a, "-" * n
    if n == 1:
        if a in b:
            idx = b.index(a)
            return m - 1, "-" * idx + a + "-" * (m - 1 - idx), b
        return m, a + "-" * (m - 1), b
    mid = n // 2
    left = _last_row(a[:mid], b)
    right = _last_row(a[mid:][::-1], b[::-1])[::-1]
    split = min(range(m + 1), key=lambda j: left[j] + right[j])
    d1, a1, b1 = hirschberg_align(a[:mid], b[:split])
    d2, a2, b2 = hirschberg_align(a[mid:], b[split:])
    return d1 + d2, a1 + a2, b1 + b2


def ukkonen_banded(a: str, b: str) -> int:
    """Ukkonen (1985) exponential-doubling banded O(kn) exact edit distance."""
    n, m = len(a), len(b)
    diff = abs(n - m)
    band = max(4, diff)
    INF = n + m + 5
    while True:
        prev = {j: j for j in range(0, min(m, band) + 1)}
        for i in range(1, n + 1):
            ai = a[i - 1]
            lo = max(0, i - band)
            hi = min(m, i + band)
            cur = {}
            for j in range(lo, hi + 1):
                if j == 0:
                    cur[0] = i
                    continue
                v = INF
                if j in prev:
                    v = min(v, prev[j] + 1)
                if (j - 1) in cur:
                    v = min(v, cur[j - 1] + 1)
                if (j - 1) in prev:
                    v = min(v, prev[j - 1] + (0 if ai == b[j - 1] else 1))
                cur[j] = v
            prev = cur
        ans = prev.get(m, INF)
        if ans <= band or band >= max(n, m):
            return ans
        band *= 2
