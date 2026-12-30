"""Suffix Array (O(n log n) Prefix Doubling), Kasai O(n) LCP Array, Binary Substring Search & LRS."""
from __future__ import annotations
from typing import List, Tuple


def build_suffix_array(s: str) -> List[int]:
    n = len(s)
    if n == 0:
        return []
    sa = list(range(n))
    rank = [ord(c) for c in s]
    tmp = [0] * n
    k = 1
    while k < n:
        sa.sort(key=lambda i: (rank[i], rank[i + k] if i + k < n else -1))
        tmp[sa[0]] = 0
        for idx in range(1, n):
            prev, cur = sa[idx - 1], sa[idx]
            same = (rank[prev] == rank[cur]) and ((rank[prev + k] if prev + k < n else -1) == (rank[cur + k] if cur + k < n else -1))
            tmp[cur] = tmp[prev] if same else tmp[prev] + 1
        rank = tmp[:]
        if rank[sa[-1]] == n - 1:
            break
        k <<= 1
    return sa


def build_lcp_kasai(s: str, sa: List[int]) -> List[int]:
    """Kasai et al. (2001) O(n) LCP array where lcp[i] = LCP(sa[i], sa[i+1])."""
    n = len(s)
    if n <= 1:
        return []
    inv = [0] * n
    for i, pos in enumerate(sa):
        inv[pos] = i
    lcp = [0] * (n - 1)
    h = 0
    for i in range(n):
        r = inv[i]
        if r == n - 1:
            h = 0
            continue
        j = sa[r + 1]
        while i + h < n and j + h < n and s[i + h] == s[j + h]:
            h += 1
        lcp[r] = h
        if h > 0:
            h -= 1
    return lcp


def search_pattern(s: str, sa: List[int], pattern: str) -> List[int]:
    """O(|pattern| log n) binary search for all occurrences of pattern."""
    if not pattern or not sa:
        return []
    n, m = len(s), len(pattern)
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if s[sa[mid]:sa[mid] + m] < pattern:
            lo = mid + 1
        else:
            hi = mid
    left = lo
    hi = n
    while lo < hi:
        mid = (lo + hi) // 2
        if s[sa[mid]:sa[mid] + m] <= pattern:
            lo = mid + 1
        else:
            hi = mid
    return sorted(sa[left:lo])


def longest_repeated_substring(s: str) -> Tuple[str, int]:
    sa = build_suffix_array(s)
    lcp = build_lcp_kasai(s, sa)
    if not lcp:
        return "", 0
    best_i = max(range(len(lcp)), key=lambda i: lcp[i])
    length = lcp[best_i]
    return s[sa[best_i]:sa[best_i] + length], length
