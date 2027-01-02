import math
import numpy as np


def generate_array(n: int, dist: str, seed: int) -> list[int]:
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be a non-negative integer")
    rng = np.random.default_rng(seed)
    if dist == "random":
        # 30-bit unsigned integers -> 4 passes of 8-bit radix
        return [int(x) for x in rng.integers(0, 1 << 30, size=n)]
    if dist == "nearly_sorted":
        arr = list(range(n))
        swaps = max(1, n // 20)
        for _ in range(swaps):
            i = int(rng.integers(0, max(1, n)))
            j = min(n - 1, max(0, i + int(rng.integers(-12, 13))))
            arr[i], arr[j] = arr[j], arr[i]
        return arr
    if dist == "few_unique":
        return [int(x) for x in rng.integers(0, 32, size=n)]
    if dist == "reverse":
        return list(range(n, 0, -1))
    raise ValueError(f"Unknown distribution: {dist}")


def mergesort(arr: list[int]) -> list[int]:
    """Bottom-up iterative stable mergesort using ping-pong buffer swapping."""
    a = list(arr)
    n = len(a)
    if n <= 1:
        return a
    buf = [0] * n
    width = 1
    while width < n:
        step = width * 2
        for left in range(0, n, step):
            mid = min(left + width, n)
            right = min(left + step, n)
            i, j, k = left, mid, left
            while i < mid and j < right:
                if a[i] <= a[j]:
                    buf[k] = a[i]
                    i += 1
                else:
                    buf[k] = a[j]
                    j += 1
                k += 1
            if i < mid:
                buf[k : k + (mid - i)] = a[i:mid]
            elif j < right:
                buf[k : k + (right - j)] = a[j:right]
        a, buf = buf, a
        width = step
    return a


def _heapsort_range(a: list[int], lo: int, hi: int) -> None:
    """In-place heapsort on slice a[lo:hi]."""
    n = hi - lo
    if n <= 1:
        return

    def sift(start: int, end: int) -> None:
        root = start
        while True:
            child = 2 * root + 1
            if child >= end:
                break
            if child + 1 < end and a[lo + child] < a[lo + child + 1]:
                child += 1
            if a[lo + root] < a[lo + child]:
                a[lo + root], a[lo + child] = a[lo + child], a[lo + root]
                root = child
            else:
                break

    for start in range(n // 2 - 1, -1, -1):
        sift(start, n)
    for end in range(n - 1, 0, -1):
        a[lo], a[lo + end] = a[lo + end], a[lo]
        sift(0, end)


def heapsort(arr: list[int]) -> list[int]:
    """In-place binary max-heap sort."""
    a = list(arr)
    _heapsort_range(a, 0, len(a))
    return a


def _insertion_sort(a: list[int], lo: int, hi: int) -> None:
    for i in range(lo + 1, hi):
        key = a[i]
        j = i - 1
        while j >= lo and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key


def _median_of_three_value(a: list[int], lo: int, mid: int, hi_m1: int) -> int:
    x, y, z = a[lo], a[mid], a[hi_m1]
    if x < y:
        if y < z:
            return y
        return z if x < z else x
    if x < z:
        return x
    return z if y < z else y


def introsort(arr: list[int]) -> list[int]:
    """Introsort: in-place median-of-three 3-way quicksort + in-place heapsort fallback + insertion sort."""
    a = list(arr)
    n = len(a)
    if n <= 1:
        return a
    max_depth = 2 * int(math.log2(n))
    stack: list[tuple[int, int, int]] = [(0, n, max_depth)]
    while stack:
        lo, hi, depth = stack.pop()
        size = hi - lo
        if size <= 16:
            _insertion_sort(a, lo, hi)
            continue
        if depth == 0:
            _heapsort_range(a, lo, hi)
            continue
        mid = (lo + hi) >> 1
        pivot = _median_of_three_value(a, lo, mid, hi - 1)
        lt, i, gt = lo, lo, hi - 1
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
        # Push larger subrange first to bound stack depth to O(log n)
        left_sz = lt - lo
        right_sz = hi - (gt + 1)
        if left_sz > right_sz:
            if left_sz > 1:
                stack.append((lo, lt, depth - 1))
            if right_sz > 1:
                stack.append((gt + 1, hi, depth - 1))
        else:
            if right_sz > 1:
                stack.append((gt + 1, hi, depth - 1))
            if left_sz > 1:
                stack.append((lo, lt, depth - 1))
    return a


def lsd_radix_sort(arr: list[int], base_bits: int = 8) -> list[int]:
    """Stable LSD Radix Sort using Python arbitrary-precision ints (handles negatives & int64 safely)."""
    if isinstance(base_bits, bool) or not isinstance(base_bits, int) or base_bits <= 0:
        raise ValueError("base_bits must be a positive integer")
    n = len(arr)
    if n <= 1:
        return [int(x) for x in arr]
    a = [int(x) for x in arr]
    mn = min(a)
    if mn < 0:
        a = [x - mn for x in a]
    mx = max(a)
    base = 1 << base_bits
    mask = base - 1
    shift = 0
    buf = [0] * n
    while (mx >> shift) > 0:
        counts = [0] * base
        for x in a:
            counts[(x >> shift) & mask] += 1
        total = 0
        for i in range(base):
            c = counts[i]
            counts[i] = total
            total += c
        for x in a:
            b = (x >> shift) & mask
            buf[counts[b]] = x
            counts[b] += 1
        a, buf = buf, a
        shift += base_bits
    if mn < 0:
        a = [x + mn for x in a]
    return a
