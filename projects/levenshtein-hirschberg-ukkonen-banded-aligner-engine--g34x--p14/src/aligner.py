"""Multi-algorithm edit distance & optimal sequence alignment engine (V2 hardened)."""
from __future__ import annotations
import argparse
import json
from typing import List, Optional, Tuple


def levenshtein_dp(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (0 if ca == cb else 1))
        prev = cur
    return prev[-1]


def ukkonen_banded_distance(a: str, b: str, max_k: int) -> Optional[int]:
    if max_k < 0:
        raise ValueError("max_k must be >= 0")
    m, n = len(a), len(b)
    if abs(m - n) > max_k:
        return None
    INF = max_k + 1
    prev = [j if j <= max_k else INF for j in range(n + 1)]
    for i in range(1, m + 1):
        low = max(1, i - max_k)
        high = min(n, i + max_k)
        cur = [INF] * (n + 1)
        if i <= max_k:
            cur[0] = i
        ca = a[i - 1]
        row_min = cur[0]
        for j in range(low, high + 1):
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (0 if ca == b[j - 1] else 1))
            cur[j] = v
            if v < row_min:
                row_min = v
        if row_min > max_k:
            return None
        prev = cur
    return prev[n] if prev[n] <= max_k else None


def _last_row_costs(a: str, b: str) -> List[int]:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (0 if ca == cb else 1))
        prev = cur
    return prev


def hirschberg_align(a: str, b: str, gap: str = "-") -> Tuple[str, str, int]:
    """Hirschberg divide-and-conquer optimal global alignment in O(m+n) linear space."""
    if len(gap) != 1:
        raise ValueError("gap must be a single character")
    if gap in a or gap in b:
        raise ValueError(f"Input sequences must not contain the gap sentinel character {gap!r}")
    return _hirschberg_rec(a, b, gap)


def _hirschberg_rec(a: str, b: str, gap: str) -> Tuple[str, str, int]:
    m, n = len(a), len(b)
    if m == 0:
        return (gap * n, b, n)
    if n == 0:
        return (a, gap * m, m)
    if m == 1:
        if a[0] in b:
            pos = b.index(a[0])
            return (gap * pos + a[0] + gap * (n - pos - 1), b, n - 1)
        return (a[0] + gap * (n - 1), b, n)
    mid = m // 2
    score_l = _last_row_costs(a[:mid], b)
    score_r = _last_row_costs(a[mid:][::-1], b[::-1])[::-1]
    split = min(range(n + 1), key=lambda j: score_l[j] + score_r[j])
    al1, bl1, d1 = _hirschberg_rec(a[:mid], b[:split], gap)
    al2, bl2, d2 = _hirschberg_rec(a[mid:], b[split:], gap)
    return (al1 + al2, bl1 + bl2, d1 + d2)


def damerau_levenshtein_osa(a: str, b: str) -> int:
    """Optimal String Alignment (restricted Damerau-Levenshtein: no substring edited more than once)."""
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, dp[i - 2][j - 2] + 1)
            dp[i][j] = best
    return dp[m][n]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Multi-Algorithm Sequence Aligner")
    ap.add_argument("a")
    ap.add_argument("b")
    args = ap.parse_args()
    al_a, al_b, dist = hirschberg_align(args.a, args.b)
    print(json.dumps({"distance": dist, "osa": damerau_levenshtein_osa(args.a, args.b), "align_a": al_a, "align_b": al_b}))
