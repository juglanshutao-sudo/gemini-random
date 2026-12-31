"""Gap-sequence & elementary in-place sorts: Shell (Ciura), Shell (Knuth), Comb Sort (1.3), Cocktail Shaker."""
from __future__ import annotations

import math
from typing import Sequence

CIURA_BASE = (1, 4, 10, 23, 57, 132, 301, 701, 1750)


def _ciura_gaps(n: int) -> list[int]:
    gaps = [g for g in CIURA_BASE if g < n]
    while gaps and int(gaps[-1] * 2.25) < n:
        gaps.append(int(gaps[-1] * 2.25))
    return list(reversed(gaps)) if gaps else [1]


def _knuth_gaps(n: int) -> list[int]:
    gaps = []
    h = 1
    while h < n:
        gaps.append(h)
        h = 3 * h + 1
    return list(reversed(gaps)) if gaps else [1]


def shell_sort_ciura(data: Sequence[int]) -> list[int]:
    """Shell Sort with Marcin Ciura's empirical gap sequence."""
    a = list(data)
    n = len(a)
    for gap in _ciura_gaps(n):
        for i in range(gap, n):
            temp = a[i]
            j = i
            while j >= gap and a[j - gap] > temp:
                a[j] = a[j - gap]
                j -= gap
            a[j] = temp
    return a


def shell_sort_knuth(data: Sequence[int]) -> list[int]:
    """Shell Sort with Knuth's (3^k - 1) / 2 gap sequence."""
    a = list(data)
    n = len(a)
    for gap in _knuth_gaps(n):
        for i in range(gap, n):
            temp = a[i]
            j = i
            while j >= gap and a[j - gap] > temp:
                a[j] = a[j - gap]
                j -= gap
            a[j] = temp
    return a


def comb_sort(data: Sequence[int], shrink: float = 1.3) -> list[int]:
    """Comb Sort with shrink factor 1.3 eliminating turtle elements."""
    if isinstance(shrink, bool) or not isinstance(shrink, (int, float)) or not math.isfinite(shrink) or shrink <= 1.0:
        raise ValueError("shrink must be > 1.0")
    a = list(data)
    n = len(a)
    gap = n
    swapped = True
    while gap > 1 or swapped:
        gap = int(gap / shrink)
        if gap < 1:
            gap = 1
        swapped = False
        for i in range(0, n - gap):
            if a[i] > a[i + gap]:
                a[i], a[i + gap] = a[i + gap], a[i]
                swapped = True
    return a


def cocktail_shaker_sort(data: Sequence[int]) -> list[int]:
    """Bidirectional Cocktail Shaker Sort (fast on nearly-sorted data, O(n^2) worst case)."""
    a = list(data)
    start = 0
    end = len(a) - 1
    while start < end:
        new_end = start
        for i in range(start, end):
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                new_end = i
        end = new_end
        if start >= end:
            break
        new_start = end
        for i in range(end, start, -1):
            if a[i - 1] > a[i]:
                a[i - 1], a[i] = a[i], a[i - 1]
                new_start = i
        start = new_start
    return a
