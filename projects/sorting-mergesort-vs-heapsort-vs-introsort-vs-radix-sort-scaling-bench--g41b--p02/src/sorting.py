import math
import numpy as np


def make_array(n, dist="random", seed=0):
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be an integer >= 0")
    if dist not in ("random", "nearly_sorted", "few_unique"):
        raise ValueError(f"Unknown dist: {dist}")
    rng = np.random.default_rng(seed)
    if dist == "random":
        return rng.integers(0, 1 << 20, size=n, dtype=np.int64).tolist()
    if dist == "few_unique":
        return rng.integers(0, 32, size=n, dtype=np.int64).tolist()
    arr = list(range(n))
    swaps = max(1, n // 25)
    for _ in range(swaps):
        if n > 1:
            i = int(rng.integers(0, n))
            j = min(n - 1, max(0, i + int(rng.integers(-5, 6))))
            arr[i], arr[j] = arr[j], arr[i]
    return arr


def mergesort(arr):
    a = list(arr)
    n = len(a)
    if n <= 1:
        return a
    width = 1
    buf = [0] * n
    while width < n:
        for i in range(0, n, 2 * width):
            mid = min(i + width, n)
            right = min(i + 2 * width, n)
            l, r, k = i, mid, i
            while l < mid and r < right:
                if a[l] <= a[r]:
                    buf[k] = a[l]; l += 1
                else:
                    buf[k] = a[r]; r += 1
                k += 1
            while l < mid:
                buf[k] = a[l]; l += 1; k += 1
            while r < right:
                buf[k] = a[r]; r += 1; k += 1
            a[i:right] = buf[i:right]
        width *= 2
    return a


def _sift_down(a, start, end):
    root = start
    while True:
        child = 2 * root + 1
        if child >= end:
            break
        if child + 1 < end and a[child] < a[child + 1]:
            child += 1
        if a[root] < a[child]:
            a[root], a[child] = a[child], a[root]
            root = child
        else:
            break


def heapsort(arr):
    a = list(arr)
    n = len(a)
    for start in range(n // 2 - 1, -1, -1):
        _sift_down(a, start, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        _sift_down(a, 0, end)
    return a


def _insertion_sort(a, lo, hi):
    for i in range(lo + 1, hi):
        key = a[i]
        j = i - 1
        while j >= lo and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key


def introsort(arr):
    a = list(arr)
    n = len(a)
    if n <= 1:
        return a
    max_depth = 2 * int(math.log2(n))
    stack = [(0, n, max_depth)]
    while stack:
        lo, hi, depth = stack.pop()
        size = hi - lo
        if size <= 16:
            _insertion_sort(a, lo, hi)
            continue
        if depth == 0:
            sub = heapsort(a[lo:hi])
            a[lo:hi] = sub
            continue
        mid = (lo + hi) // 2
        # Median-of-three pivot
        pvals = sorted([(a[lo], lo), (a[mid], mid), (a[hi - 1], hi - 1)])
        pivot = pvals[1][0]
        # 3-way Dutch National Flag partition (handles duplicates cleanly)
        lt, i, gt = lo, lo, hi - 1
        while i <= gt:
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]; lt += 1; i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]; gt -= 1
            else:
                i += 1
        stack.append((lo, lt, depth - 1))
        stack.append((gt + 1, hi, depth - 1))
    return a


def lsd_radix_sort(arr, base_bits=8):
    a = list(arr)
    n = len(a)
    if n <= 1:
        return a
    mn = min(a)
    if mn < 0:
        a = [x - mn for x in a]
    mx = max(a)
    base = 1 << base_bits
    mask = base - 1
    shift = 0
    buf = [0] * n
    while (mx >> shift) > 0:
        cnt = [0] * base
        for x in a:
            cnt[(x >> shift) & mask] += 1
        total = 0
        for i in range(base):
            c = cnt[i]
            cnt[i] = total
            total += c
        for x in a:
            d = (x >> shift) & mask
            buf[cnt[d]] = x
            cnt[d] += 1
        a, buf = buf, a
        shift += base_bits
    if mn < 0:
        a = [x + mn for x in a]
    return a
