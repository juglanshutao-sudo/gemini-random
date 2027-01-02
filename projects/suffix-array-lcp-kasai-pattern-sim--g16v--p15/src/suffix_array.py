"""Suffix Array (O(n log n) Radix Prefix Doubling) & Kasai O(n) LCP Engine (V2)."""
from __future__ import annotations
from typing import List, Tuple


def build_suffix_array(s: str) -> List[int]:
    """True O(n log n) prefix-doubling suffix array using two-pass counting sort."""
    n = len(s)
    if n == 0:
        return []
    if n == 1:
        return [0]
    # Coordinate-compress Unicode characters to [1..m]
    chars = sorted(set(s))
    c2i = {ch: i + 1 for i, ch in enumerate(chars)}
    rank = [c2i[ch] for ch in s]
    sa = list(range(n))
    max_r = len(chars) + 1
    k = 1
    while k < n:
        # Counting sort by second key (rank[i+k] or 0)
        cnt = [0] * (max_r + 1)
        for i in sa:
            key2 = rank[i + k] if i + k < n else 0
            cnt[key2] += 1
        for i in range(1, len(cnt)):
            cnt[i] += cnt[i - 1]
        tmp_sa = [0] * n
        for i in reversed(sa):
            key2 = rank[i + k] if i + k < n else 0
            cnt[key2] -= 1
            tmp_sa[cnt[key2]] = i

        # Counting sort by first key (rank[i])
        cnt = [0] * (max_r + 1)
        for i in tmp_sa:
            cnt[rank[i]] += 1
        for i in range(1, len(cnt)):
            cnt[i] += cnt[i - 1]
        for i in reversed(tmp_sa):
            key1 = rank[i]
            cnt[key1] -= 1
            sa[cnt[key1]] = i

        tmp_r = [0] * n
        r = 1
        tmp_r[sa[0]] = r
        for idx in range(1, n):
            prev, curr = sa[idx - 1], sa[idx]
            p2 = rank[prev + k] if prev + k < n else 0
            c2 = rank[curr + k] if curr + k < n else 0
            if rank[prev] != rank[curr] or p2 != c2:
                r += 1
            tmp_r[curr] = r
        rank = tmp_r
        max_r = r + 1
        if r == n:
            break
        k <<= 1
    return sa


def build_lcp_kasai(s: str, sa: List[int]) -> List[int]:
    n = len(s)
    if len(sa) != n:
        raise ValueError(f"sa length ({len(sa)}) must equal string length ({n}).")
    if n == 0:
        return []
    rank = [0] * n
    for i, pos in enumerate(sa):
        rank[pos] = i
    lcp = [0] * n
    h = 0
    for i in range(n):
        r = rank[i]
        if r > 0:
            j = sa[r - 1]
            while i + h < n and j + h < n and s[i + h] == s[j + h]:
                h += 1
            lcp[r] = h
            if h > 0:
                h -= 1
    return lcp


def pattern_search(s: str, sa: List[int], pattern: str) -> List[int]:
    if not pattern:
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
    lo, hi = left, n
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
    best_idx = max(range(len(lcp)), key=lambda i: lcp[i])
    best_len = lcp[best_idx]
    return s[sa[best_idx]:sa[best_idx] + best_len], best_len


def count_distinct_substrings(s: str) -> int:
    n = len(s)
    sa = build_suffix_array(s)
    lcp = build_lcp_kasai(s, sa)
    return n * (n + 1) // 2 - sum(lcp)
