"""Instrumented sorting algorithms (V2): Quicksort-3Way, PDQSort (with fast-paths & pattern-break), Timsort, LSD Radix-256."""

from __future__ import annotations
import math
import numpy as np


class Counter:
    __slots__ = ("comps", "writes")

    def __init__(self) -> None:
        self.comps = 0
        self.writes = 0


def generate_distribution(kind: str, n: int, seed: int = 0) -> list[int]:
    rng = np.random.default_rng(seed)
    if kind == "uniform":
        return rng.integers(0, 1_000_000, size=n).tolist()
    if kind == "nearly_sorted":
        arr = np.arange(n, dtype=np.int64)
        swaps = max(1, n // 40)
        idx = rng.integers(0, n, size=(swaps, 2))
        for a, b in idx:
            arr[a], arr[b] = arr[b], arr[a]
        return arr.tolist()
    if kind == "pipe_organ":
        half = n // 2
        return list(range(half)) + list(range(n - half, 0, -1))
    if kind == "zipf_duplicates":
        vals = rng.zipf(1.5, size=n)
        return np.clip(vals, 1, 200).tolist()
    if kind == "reversed":
        return list(range(n, 0, -1))
    if kind == "anti_qsort":
        # Musser-style median-of-3 killer sequence
        half = n // 2
        out = [0] * n
        for i in range(half):
            out[i] = 2 * i + 1 if i % 2 == 0 else n - 2 * i
        for i in range(half, n):
            out[i] = 2 * (i - half)
        return out
    raise ValueError(f"Unknown distribution: {kind}")


def _insertion_sort(arr: list[int], lo: int, hi: int, c: Counter) -> None:
    for i in range(lo + 1, hi + 1):
        key = arr[i]
        j = i - 1
        while j >= lo:
            c.comps += 1
            if arr[j] > key:
                arr[j + 1] = arr[j]
                c.writes += 1
                j -= 1
            else:
                break
        arr[j + 1] = key
        c.writes += 1


def _heap_sort_range(arr: list[int], lo: int, hi: int, c: Counter) -> None:
    length = hi - lo + 1

    def sift_down(start: int, end: int) -> None:
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end:
                c.comps += 1
                if arr[lo + child] < arr[lo + child + 1]:
                    child += 1
            c.comps += 1
            if arr[lo + root] < arr[lo + child]:
                arr[lo + root], arr[lo + child] = arr[lo + child], arr[lo + root]
                c.writes += 2
                root = child
            else:
                break

    for start in range((length - 2) // 2, -1, -1):
        sift_down(start, length - 1)
    for end in range(length - 1, 0, -1):
        arr[lo], arr[lo + end] = arr[lo + end], arr[lo]
        c.writes += 2
        sift_down(0, end - 1)


def _sort3(arr: list[int], a: int, b: int, d: int, c: Counter) -> None:
    c.comps += 2
    if arr[b] < arr[a]:
        arr[a], arr[b] = arr[b], arr[a]
        c.writes += 2
    if arr[d] < arr[a]:
        arr[a], arr[d] = arr[d], arr[a]
        c.writes += 2
    c.comps += 1
    if arr[d] < arr[b]:
        arr[b], arr[d] = arr[d], arr[b]
        c.writes += 2


def quicksort_3way(data: list[int]) -> tuple[list[int], Counter]:
    """3-way Dutch National Flag Quicksort with median-of-3 pivot (no self-swap overcounting)."""
    arr = list(data)
    c = Counter()
    if len(arr) <= 1:
        return arr, c
    stack = [(0, len(arr) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo < 16:
            _insertion_sort(arr, lo, hi, c)
            continue
        mid = (lo + hi) // 2
        _sort3(arr, lo, mid, hi, c)
        pivot = arr[mid]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            c.comps += 1
            if arr[i] < pivot:
                if lt != i:
                    arr[lt], arr[i] = arr[i], arr[lt]
                    c.writes += 2
                lt += 1
                i += 1
            else:
                c.comps += 1
                if arr[i] > pivot:
                    if i != gt:
                        arr[i], arr[gt] = arr[gt], arr[i]
                        c.writes += 2
                    gt -= 1
                else:
                    i += 1
        if lt - 1 > lo:
            stack.append((lo, lt - 1))
        if hi > gt + 1:
            stack.append((gt + 1, hi))
    return arr, c


def _check_monotonic_fastpath(arr: list[int], lo: int, hi: int, c: Counter) -> bool:
    """Detect already-sorted or strictly-reversed subarray in O(n) and reverse in-place if descending."""
    asc = True
    desc = True
    for i in range(lo + 1, hi + 1):
        c.comps += 1
        if arr[i] < arr[i - 1]:
            asc = False
        elif arr[i] > arr[i - 1]:
            desc = False
        if not asc and not desc:
            return False
    if asc:
        return True
    if desc:
        l, r = lo, hi
        while l < r:
            arr[l], arr[r] = arr[r], arr[l]
            c.writes += 2
            l += 1
            r -= 1
        return True
    return False


def pdqsort(data: list[int]) -> tuple[list[int], Counter]:
    """Pattern-Defeating Quicksort: monotonic fast-path, Tukey ninther, pattern-breaking swaps, heapsort fallback."""
    arr = list(data)
    c = Counter()
    n = len(arr)
    if n <= 1:
        return arr, c
    bad_allowed = max(1, int(math.log2(n)))
    stack = [(0, n - 1, bad_allowed)]
    while stack:
        lo, hi, bad = stack.pop()
        size = hi - lo + 1
        if size <= 16:
            _insertion_sort(arr, lo, hi, c)
            continue
        if _check_monotonic_fastpath(arr, lo, hi, c):
            continue
        if bad == 0:
            _heap_sort_range(arr, lo, hi, c)
            continue

        mid = (lo + hi) // 2
        if size > 128:
            # Tukey's ninther
            s = size // 4
            _sort3(arr, lo, lo + s, lo + 2 * s, c)
            _sort3(arr, mid - s, mid, mid + s, c)
            _sort3(arr, hi - 2 * s, hi - s, hi, c)
            _sort3(arr, lo + s, mid, hi - s, c)
        else:
            _sort3(arr, lo, mid, hi, c)

        pivot = arr[mid]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            c.comps += 1
            if arr[i] < pivot:
                if lt != i:
                    arr[lt], arr[i] = arr[i], arr[lt]
                    c.writes += 2
                lt += 1
                i += 1
            else:
                c.comps += 1
                if arr[i] > pivot:
                    if i != gt:
                        arr[i], arr[gt] = arr[gt], arr[i]
                        c.writes += 2
                    gt -= 1
                else:
                    i += 1

        left_sz = lt - lo
        right_sz = hi - gt
        unbalanced = left_sz < size // 8 or right_sz < size // 8
        next_bad = bad - 1 if unbalanced else bad
        if unbalanced and next_bad > 0:
            # Deterministic pattern-breaking swaps
            if left_sz >= 16:
                q = left_sz // 4
                arr[lo], arr[lo + q] = arr[lo + q], arr[lo]
                c.writes += 2
            if right_sz >= 16:
                q = right_sz // 4
                arr[gt + 1], arr[gt + 1 + q] = arr[gt + 1 + q], arr[gt + 1]
                c.writes += 2
        if lt - 1 > lo:
            stack.append((lo, lt - 1, next_bad))
        if hi > gt + 1:
            stack.append((gt + 1, hi, next_bad))
    return arr, c


def timsort_instrumented(data: list[int]) -> tuple[list[int], Counter]:
    """Instrumented Timsort-style natural-run detection + insertion minrun + merge (symmetric write accounting)."""
    arr = list(data)
    c = Counter()
    n = len(arr)
    if n <= 1:
        return arr, c
    minrun = 32
    runs: list[tuple[int, int]] = []
    i = 0
    while i < n:
        run_lo = i
        i += 1
        if i < n:
            c.comps += 1
            if arr[i] < arr[i - 1]:
                while i < n:
                    c.comps += 1
                    if arr[i] < arr[i - 1]:
                        i += 1
                    else:
                        break
                l, r = run_lo, i - 1
                while l < r:
                    arr[l], arr[r] = arr[r], arr[l]
                    c.writes += 2
                    l += 1
                    r -= 1
            else:
                while i < n:
                    c.comps += 1
                    if arr[i] >= arr[i - 1]:
                        i += 1
                    else:
                        break
        run_hi = min(n - 1, max(i - 1, run_lo + minrun - 1))
        if run_hi >= i:
            _insertion_sort(arr, run_lo, run_hi, c)
            i = run_hi + 1
        runs.append((run_lo, i - 1))

    while len(runs) > 1:
        next_runs = []
        for idx in range(0, len(runs), 2):
            if idx + 1 == len(runs):
                next_runs.append(runs[idx])
                continue
            lo1, hi1 = runs[idx]
            lo2, hi2 = runs[idx + 1]
            left = arr[lo1 : hi1 + 1]
            right = arr[lo2 : hi2 + 1]
            # Symmetric write accounting for auxiliary merge buffers
            c.writes += len(left) + len(right)
            p, q, k = 0, 0, lo1
            while p < len(left) and q < len(right):
                c.comps += 1
                if left[p] <= right[q]:
                    arr[k] = left[p]
                    p += 1
                else:
                    arr[k] = right[q]
                    q += 1
                c.writes += 1
                k += 1
            while p < len(left):
                arr[k] = left[p]
                p += 1
                k += 1
                c.writes += 1
            while q < len(right):
                arr[k] = right[q]
                q += 1
                k += 1
                c.writes += 1
            next_runs.append((lo1, hi2))
        runs = next_runs
    return arr, c


def lsd_radix_sort(data: list[int]) -> tuple[list[int], Counter]:
    """Base-256 non-comparative LSD Radix Sort for non-negative integers."""
    arr = list(data)
    c = Counter()
    if len(arr) <= 1:
        return arr, c
    if any(not isinstance(v, (int, np.integer)) or v < 0 for v in arr):
        raise ValueError("LSD radix sort requires non-negative integers.")
    max_val = max(arr)
    shift = 0
    n = len(arr)
    buf = [0] * n
    while (max_val >> shift) > 0:
        counts = [0] * 256
        for v in arr:
            counts[(v >> shift) & 0xFF] += 1
        pos = 0
        for b in range(256):
            cnt = counts[b]
            counts[b] = pos
            pos += cnt
        for v in arr:
            bucket = (v >> shift) & 0xFF
            buf[counts[bucket]] = v
            counts[bucket] += 1
            c.writes += 1
        arr, buf = buf, arr
        shift += 8
    return arr, c
