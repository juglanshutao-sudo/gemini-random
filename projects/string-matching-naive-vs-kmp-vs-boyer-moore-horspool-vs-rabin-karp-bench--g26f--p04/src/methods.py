"""Exact string matching algorithms with identical comparison-counting instrumentation:
1. Naive Brute-Force
2. Knuth-Morris-Pratt (KMP 1977)
3. Boyer-Moore-Horspool (BMH 1980)
4. Rabin-Karp (1987) rolling hash + exact verification
"""
from __future__ import annotations
from typing import List, Tuple


def search_naive(text: str, pattern: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    matches: List[int] = []
    cmps = 0
    for i in range(n - m + 1):
        j = 0
        while j < m:
            cmps += 1
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            matches.append(i)
    return matches, cmps


def search_kmp(text: str, pattern: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    lps = [0] * m
    length = 0
    i = 1
    cmps = 0
    while i < m:
        cmps += 1
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length != 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1

    matches: List[int] = []
    i = j = 0
    while i < n:
        cmps += 1
        if text[i] == pattern[j]:
            i += 1
            j += 1
            if j == m:
                matches.append(i - j)
                j = lps[j - 1]
        elif j != 0:
            j = lps[j - 1]
        else:
            i += 1
    return matches, cmps


def search_bmh(text: str, pattern: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    shift = {pattern[k]: m - 1 - k for k in range(m - 1)}
    matches: List[int] = []
    cmps = 0
    i = 0
    limit = n - m
    while i <= limit:
        j = m - 1
        while j >= 0:
            cmps += 1
            if text[i + j] != pattern[j]:
                break
            j -= 1
        if j < 0:
            matches.append(i)
        i += shift.get(text[i + m - 1], m)
    return matches, cmps


def search_rabin_karp(text: str, pattern: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return [], 0
    base = 257
    mod = 1_000_000_007
    high = pow(base, m - 1, mod)
    p_hash = 0
    t_hash = 0
    for k in range(m):
        p_hash = (p_hash * base + ord(pattern[k])) % mod
        t_hash = (t_hash * base + ord(text[k])) % mod

    matches: List[int] = []
    cmps = 0
    for i in range(n - m + 1):
        if p_hash == t_hash:
            j = 0
            while j < m:
                cmps += 1
                if text[i + j] != pattern[j]:
                    break
                j += 1
            if j == m:
                matches.append(i)
        if i < n - m:
            t_hash = ((t_hash - ord(text[i]) * high) * base + ord(text[i + m])) % mod
    return matches, cmps
