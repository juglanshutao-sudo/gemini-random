"""Exact string matching algorithms with symmetric search-step instrumentation (Naive, KMP, BMH, Rabin-Karp, Two-Way)."""
from __future__ import annotations
from typing import List, Tuple


def search_naive(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    matches, ops = [], 0
    for i in range(n - m + 1):
        j = 0
        while j < m:
            ops += 1
            if text[i + j] != pat[j]:
                break
            j += 1
        if j == m:
            matches.append(i)
    return matches, ops


def search_kmp(text: str, pat: str) -> Tuple[List[int], int]:
    """KMP returning (matches, search_char_comps) — excluding O(m) LPS preprocessing for fair comparison."""
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    lps = [0] * m
    k = 0
    for i in range(1, m):
        while k > 0 and pat[k] != pat[i]:
            k = lps[k - 1]
        if pat[k] == pat[i]:
            k += 1
        lps[i] = k

    matches, ops = [], 0
    j = 0
    for i in range(n):
        while j > 0:
            ops += 1
            if text[i] == pat[j]:
                j += 1
                break
            j = lps[j - 1]
        else:
            ops += 1
            if text[i] == pat[0]:
                j = 1
        if j == m:
            matches.append(i - m + 1)
            j = lps[j - 1]
    return matches, ops


def search_bmh(text: str, pat: str) -> Tuple[List[int], int]:
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    shift = {pat[i]: m - 1 - i for i in range(m - 1)}
    matches, ops = [], 0
    i = 0
    while i <= n - m:
        j = m - 1
        while j >= 0:
            ops += 1
            if text[i + j] != pat[j]:
                break
            j -= 1
        if j < 0:
            matches.append(i)
        i += shift.get(text[i + m - 1], m)
    return matches, ops


def search_rabin_karp(text: str, pat: str) -> Tuple[List[int], int]:
    """Rabin-Karp counting both O(n) rolling-hash window checks AND exact character verifications."""
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    base = 257
    mod = 1_000_000_007
    h_pat = 0
    h_txt = 0
    pow_m = pow(base, m - 1, mod)
    for i in range(m):
        h_pat = (h_pat * base + ord(pat[i])) % mod
        h_txt = (h_txt * base + ord(text[i])) % mod
    matches, ops = [], 0
    for i in range(n - m + 1):
        ops += 1  # hash check at window i
        if h_txt == h_pat:
            j = 0
            while j < m:
                ops += 1
                if text[i + j] != pat[j]:
                    break
                j += 1
            if j == m:
                matches.append(i)
        if i < n - m:
            h_txt = ((h_txt - ord(text[i]) * pow_m) * base + ord(text[i + m])) % mod
    return matches, ops


def _max_suffix(pat: str, reverse_order: bool) -> Tuple[int, int]:
    m = len(pat)
    ms = -1
    j = 0
    k = 1
    p = 1
    while j + k < m:
        a = pat[j + k]
        b = pat[ms + k]
        less = (a > b) if reverse_order else (a < b)
        greater = (a < b) if reverse_order else (a > b)
        if less:
            j += k
            k = 1
            p = j - ms
        elif a == b:
            if k != p:
                k += 1
            else:
                j += p
                k = 1
        elif greater:
            ms = j
            j = ms + 1
            k = 1
            p = 1
    return ms, p


def search_two_way(text: str, pat: str) -> Tuple[List[int], int]:
    """Crochemore-Perrin (1991) Two-Way exact string matching (O(n+m) time, true O(1) extra space)."""
    n, m = len(text), len(pat)
    if m == 0 or m > n:
        return [], 0
    ms1, p1 = _max_suffix(pat, False)
    ms2, p2 = _max_suffix(pat, True)
    ell, per = (ms1, p1) if ms1 > ms2 else (ms2, p2)

    # True O(1) space periodic-left check without slice allocation
    periodic_left = (per + ell + 1 <= m) and all(pat[idx] == pat[idx + per] for idx in range(ell + 1))

    matches, ops = [], 0
    j = 0
    memory = -1
    while j <= n - m:
        if periodic_left:
            i = max(ell, memory) + 1
            while i < m:
                ops += 1
                if pat[i] != text[i + j]:
                    break
                i += 1
            if i >= m:
                i = ell
                while i > memory:
                    ops += 1
                    if pat[i] != text[i + j]:
                        break
                    i -= 1
                if i <= memory:
                    matches.append(j)
                j += per
                memory = m - per - 1
            else:
                j += i - ell
                memory = -1
        else:
            per_non = max(ell + 1, m - ell - 1) + 1
            i = ell + 1
            while i < m:
                ops += 1
                if pat[i] != text[i + j]:
                    break
                i += 1
            if i >= m:
                i = ell
                while i >= 0:
                    ops += 1
                    if pat[i] != text[i + j]:
                        break
                    i -= 1
                if i < 0:
                    matches.append(j)
                j += per_non
            else:
                j += i - ell
    return matches, ops
