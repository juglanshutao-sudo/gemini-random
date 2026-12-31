"""Sorted-array search algorithms: Binary, Interpolation, Exponential (Galloping), and Jump Search."""
from __future__ import annotations

import math
from typing import Sequence


def _validate_target(target: int) -> int:
    if isinstance(target, bool) or not isinstance(target, (int, float)):
        raise TypeError("target must be numeric")
    if isinstance(target, float) and (math.isnan(target) or math.isinf(target)):
        raise ValueError("target must be finite")
    return target


def binary_search(arr: Sequence[int], target: int) -> int:
    """Standard iterative binary search returning index or -1."""
    _validate_target(target)
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) >> 1
        val = arr[mid]
        if val == target:
            return mid
        if val < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def interpolation_search(arr: Sequence[int], target: int) -> int:
    """Interpolation search exploiting linear value distribution; O(log log n) on uniform data."""
    _validate_target(target)
    lo, hi = 0, len(arr) - 1
    while lo <= hi and arr[lo] <= target <= arr[hi]:
        if lo == hi:
            return lo if arr[lo] == target else -1
        denom = arr[hi] - arr[lo]
        if denom == 0:
            return lo if arr[lo] == target else -1
        pos = int(lo + ((target - arr[lo]) * (hi - lo)) // denom)
        if pos < lo:
            pos = lo
        elif pos > hi:
            pos = hi
        val = arr[pos]
        if val == target:
            return pos
        if val < target:
            lo = pos + 1
        else:
            hi = pos - 1
    return -1


def exponential_search(arr: Sequence[int], target: int) -> int:
    """Exponential (galloping) search: O(log i) where i is target index."""
    _validate_target(target)
    n = len(arr)
    if n == 0:
        return -1
    if arr[0] == target:
        return 0
    bound = 1
    while bound < n and arr[bound] < target:
        bound <<= 1
    lo = bound >> 1
    hi = min(bound, n - 1)
    while lo <= hi:
        mid = (lo + hi) >> 1
        val = arr[mid]
        if val == target:
            return mid
        if val < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def jump_search(arr: Sequence[int], target: int) -> int:
    """Jump search with sqrt(n) block stride."""
    _validate_target(target)
    n = len(arr)
    if n == 0:
        return -1
    step = max(1, math.isqrt(n))
    prev = 0
    curr = step
    while curr < n and arr[curr - 1] < target:
        prev = curr
        curr += step
    end = min(curr, n)
    for i in range(prev, end):
        val = arr[i]
        if val == target:
            return i
        if val > target:
            return -1
    return -1
