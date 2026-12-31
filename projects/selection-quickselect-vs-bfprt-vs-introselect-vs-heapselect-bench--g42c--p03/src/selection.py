import heapq
import math
import numpy as np


def make_selection_array(n: int, dist: str, seed: int) -> list[int]:
    rng = np.random.default_rng(seed)
    if dist == "random":
        return [int(x) for x in rng.integers(0, 1 << 24, size=n)]
    if dist == "few_unique":
        return [int(x) for x in rng.integers(0, 16, size=n)]
    if dist == "organ_pipe":
        half = n // 2
        return list(range(half)) + list(range(n - half, 0, -1))
    raise ValueError(f"Unknown distribution: {dist}")


def _median_of_three_idx(a: list[int], lo: int, mid: int, hi: int) -> int:
    x, y, z = a[lo], a[mid], a[hi]
    if x < y:
        if y < z:
            return mid
        return hi if x < z else lo
    if x < z:
        return lo
    return hi if y < z else mid


def _partition_3way(a: list[int], lo: int, hi: int, pivot: int) -> tuple[int, int]:
    lt, i, gt = lo, lo, hi
    while i <= gt:
        v = a[i]
        if v < pivot:
            a[lt], a[i] = v, a[lt]
            lt += 1
            i += 1
        elif v > pivot:
            a[i], a[gt] = a[gt], v
            gt -= 1
        else:
            i += 1
    return lt, gt


def quickselect(arr: list[int], k: int) -> int:
    """Iterative 3-way Hoare Quickselect with median-of-three pivot."""
    if not arr or not (0 <= k < len(arr)):
        raise ValueError("Invalid k or empty array")
    a = list(arr)
    lo, hi = 0, len(a) - 1
    while lo < hi:
        mid = (lo + hi) >> 1
        pidx = _median_of_three_idx(a, lo, mid, hi)
        lt, gt = _partition_3way(a, lo, hi, a[pidx])
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k]
    return a[lo]


def _bfprt_select_inplace(a: list[int], lo: int, hi: int, k: int) -> int:
    while hi - lo >= 5:
        # Collect medians of groups of 5 into front of a[lo..]
        write = lo
        for start in range(lo, hi + 1, 5):
            end = min(start + 5, hi + 1)
            sub = a[start:end]
            sub.sort()
            a[start:end] = sub
            med_pos = start + (end - start) // 2
            a[write], a[med_pos] = a[med_pos], a[write]
            write += 1
        num_meds = write - lo
        pivot = _bfprt_select_inplace(a, lo, write - 1, lo + num_meds // 2)
        lt, gt = _partition_3way(a, lo, hi, pivot)
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k]
    sub = a[lo : hi + 1]
    sub.sort()
    a[lo : hi + 1] = sub
    return a[k]


def bfprt_select(arr: list[int], k: int) -> int:
    """Deterministic worst-case O(n) Median-of-Medians (BFPRT) selection."""
    if not arr or not (0 <= k < len(arr)):
        raise ValueError("Invalid k or empty array")
    a = list(arr)
    return _bfprt_select_inplace(a, 0, len(a) - 1, k)


def introselect(arr: list[int], k: int) -> int:
    """Introselect: 3-way Quickselect with BFPRT deterministic fallback when depth budget exhausts."""
    if not arr or not (0 <= k < len(arr)):
        raise ValueError("Invalid k or empty array")
    a = list(arr)
    lo, hi = 0, len(a) - 1
    budget = max(4, 2 * int(math.log2(len(a) + 1)))
    while lo < hi:
        if budget == 0:
            return _bfprt_select_inplace(a, lo, hi, k)
        budget -= 1
        mid = (lo + hi) >> 1
        pidx = _median_of_three_idx(a, lo, mid, hi)
        lt, gt = _partition_3way(a, lo, hi, a[pidx])
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k]
    return a[lo]


def heapselect(arr: list[int], k: int) -> int:
    """Partial binary-heap selection: O(n log min(k+1, n-k))."""
    if not arr or not (0 <= k < len(arr)):
        raise ValueError("Invalid k or empty array")
    n = len(arr)
    if k + 1 <= n - k:
        # Max-heap of size k+1 using negated values
        h = [-x for x in arr[: k + 1]]
        heapq.heapify(h)
        for x in arr[k + 1 :]:
            nx = -x
            if nx > h[0]:
                heapq.heapreplace(h, nx)
        return -h[0]
    m = n - k
    h = list(arr[:m])
    heapq.heapify(h)
    for x in arr[m:]:
        if x > h[0]:
            heapq.heapreplace(h, x)
    return h[0]
