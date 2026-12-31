"""Exact string matching: Shift-Or (Bitap), Sunday Quick Search, BNDM, and Two-Way (Crochemore-Perrin)."""
from __future__ import annotations

from typing import List, Tuple


def _validate(text: str, pattern: str) -> None:
    if not isinstance(text, str) or not isinstance(pattern, str):
        raise TypeError("text and pattern must be str")


def search_shift_or(text: str, pattern: str) -> Tuple[List[int], int]:
    """Shift-Or (Bitap) bit-parallel exact string matching.
    Returns (match_positions, char_reads).
    """
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1)), 0
    if m > n:
        return [], 0

    all_ones = (1 << m) - 1
    masks: dict[str, int] = {}
    for i, ch in enumerate(pattern):
        masks[ch] = masks.get(ch, all_ones) & ~(1 << i)

    state = all_ones
    match_bit = 1 << (m - 1)
    matches: List[int] = []
    reads = 0
    for i, ch in enumerate(text):
        reads += 1
        state = ((state << 1) | masks.get(ch, all_ones)) & all_ones
        if (state & match_bit) == 0:
            matches.append(i - m + 1)
    return matches, reads


def search_sunday(text: str, pattern: str) -> Tuple[List[int], int]:
    """Sunday (Quick Search) algorithm using text[i + m] shift table.
    Returns (match_positions, char_reads).
    """
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1)), 0
    if m > n:
        return [], 0

    shift: dict[str, int] = {}
    for i, ch in enumerate(pattern):
        shift[ch] = m - i

    matches: List[int] = []
    reads = 0
    i = 0
    limit = n - m
    while i <= limit:
        j = 0
        while j < m:
            reads += 1
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            matches.append(i)
        if i == limit:
            break
        reads += 1
        i += shift.get(text[i + m], m + 1)
    return matches, reads


def search_bndm(text: str, pattern: str) -> Tuple[List[int], int]:
    """BNDM (Backward Nondeterministic DAWG Matching) bit-parallel suffix matcher.
    Returns (match_positions, char_reads).
    """
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1)), 0
    if m > n:
        return [], 0

    masks: dict[str, int] = {}
    for i, ch in enumerate(pattern):
        masks[ch] = masks.get(ch, 0) | (1 << (m - 1 - i))

    all_ones = (1 << m) - 1
    top_bit = 1 << (m - 1)
    matches: List[int] = []
    reads = 0
    pos = 0
    limit = n - m
    while pos <= limit:
        j = m
        last = m
        d = all_ones
        while d != 0:
            j -= 1
            reads += 1
            d &= masks.get(text[pos + j], 0)
            if d != 0:
                if d & top_bit:
                    if j > 0:
                        last = j
                    else:
                        matches.append(pos)
                        break
                d = (d << 1) & all_ones
        pos += last
    return matches, reads


def _max_suffix(p: str, reverse_order: bool) -> Tuple[int, int]:
    m = len(p)
    ms = -1
    j = 0
    k = 1
    per = 1
    while j + k < m:
        a = p[j + k]
        b = p[ms + k]
        less = (a > b) if reverse_order else (a < b)
        greater = (a < b) if reverse_order else (a > b)
        if less:
            j += k
            k = 1
            per = j - ms
        elif a == b:
            if k != per:
                k += 1
            else:
                j += per
                k = 1
        else:
            ms = j
            j = ms + 1
            k = 1
            per = 1
    return ms, per


def search_twoway(text: str, pattern: str) -> Tuple[List[int], int]:
    """Crochemore-Perrin Two-Way algorithm: O(n) worst-case time, O(1) space.
    Returns (match_positions, char_reads).
    """
    _validate(text, pattern)
    n, m = len(text), len(pattern)
    if m == 0:
        return list(range(n + 1)), 0
    if m > n:
        return [], 0

    ms1, p1 = _max_suffix(pattern, False)
    ms2, p2 = _max_suffix(pattern, True)
    if ms1 > ms2:
        ell, per = ms1, p1
    else:
        ell, per = ms2, p2

    matches: List[int] = []
    reads = 0
    if pattern[: ell + 1] == pattern[per : per + ell + 1]:
        j = 0
        memory = -1
        while j <= n - m:
            i = max(ell, memory) + 1
            while i < m:
                reads += 1
                if pattern[i] != text[i + j]:
                    break
                i += 1
            if i >= m:
                i = ell
                while i > memory:
                    reads += 1
                    if pattern[i] != text[i + j]:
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
        per = max(ell + 1, m - ell - 1) + 1
        j = 0
        while j <= n - m:
            i = ell + 1
            while i < m:
                reads += 1
                if pattern[i] != text[i + j]:
                    break
                i += 1
            if i >= m:
                i = ell
                while i >= 0:
                    reads += 1
                    if pattern[i] != text[i + j]:
                        break
                    i -= 1
                if i < 0:
                    matches.append(j)
                j += per
            else:
                j += i - ell
    return matches, reads


MATCHERS = {
    "Shift-Or (Bitap)": search_shift_or,
    "Sunday (Quick Search)": search_sunday,
    "BNDM (Bit-Parallel)": search_bndm,
    "Two-Way (Crochemore-Perrin)": search_twoway,
}
