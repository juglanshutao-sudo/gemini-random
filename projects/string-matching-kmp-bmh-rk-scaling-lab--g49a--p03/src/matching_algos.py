"""Exact Single-Pattern String Matching (V2: 61-bit prime Rabin-Karp with Unicode-safe base)."""
from __future__ import annotations
from typing import List


def _validate(text: str, pattern: str) -> None:
    if not isinstance(text, str) or not isinstance(pattern, str):
        raise ValueError("text and pattern must be strings")


def naive_search(text: str, pattern: str) -> List[int]:
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    out = []
    for i in range(n - m + 1):
        j = 0
        while j < m and text[i + j] == pattern[j]:
            j += 1
        if j == m:
            out.append(i)
    return out


def kmp_search(text: str, pattern: str) -> List[int]:
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    lps = [0] * m
    k = 0
    for i in range(1, m):
        while k > 0 and pattern[i] != pattern[k]:
            k = lps[k - 1]
        if pattern[i] == pattern[k]:
            k += 1
            lps[i] = k
    out = []
    j = 0
    for i in range(n):
        while j > 0 and text[i] != pattern[j]:
            j = lps[j - 1]
        if text[i] == pattern[j]:
            j += 1
            if j == m:
                out.append(i - m + 1)
                j = lps[j - 1]
    return out


def bmh_search(text: str, pattern: str) -> List[int]:
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    skip = {}
    for i in range(m - 1):
        skip[pattern[i]] = m - 1 - i
    out = []
    i = 0
    last = m - 1
    while i <= n - m:
        j = last
        while j >= 0 and text[i + j] == pattern[j]:
            j -= 1
        if j < 0:
            out.append(i)
        i += skip.get(text[i + last], m)
    return out


def rabin_karp_search(text: str, pattern: str) -> List[int]:
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    base = 1_114_129  # > max Unicode codepoint 0x10FFFF
    mod = (1 << 61) - 1  # Mersenne prime 2^61 - 1
    high = pow(base, m - 1, mod)
    ph = 0
    th = 0
    for i in range(m):
        ph = (ph * base + ord(pattern[i])) % mod
        th = (th * base + ord(text[i])) % mod
    out = []
    for i in range(n - m + 1):
        if ph == th and text[i : i + m] == pattern:
            out.append(i)
        if i < n - m:
            th = ((th - ord(text[i]) * high) * base + ord(text[i + m])) % mod
    return out
