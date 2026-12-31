import numpy as np


def make_selection_array(n: int, dist: str, seed: int) -> list[int]:
    rng = np.random.default_rng(seed)
    if dist == "random":
        return rng.integers(0, n * 10, size=n).tolist()
    if dist == "few_unique":
        return rng.integers(0, 16, size=n).tolist()
    if dist == "organ_pipe":
        half = n // 2
        return list(range(half)) + list(range(n - half, 0, -1))
    raise ValueError(f"Unknown distribution: {dist}")


def _validate_k(n: int, k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer (not bool)")
    if not (0 <= k < n):
        raise ValueError("k out of range")


def _median_of_three_idx(a: list[int], lo: int, hi: int) -> int:
    mid = (lo + hi) // 2
    x, y, z = a[lo], a[mid], a[hi]
    if (x <= y <= z) or (z <= y <= x):
        return mid
    if (y <= x <= z) or (z <= x <= y):
        return lo
    return hi


def _partition_3way(a: list[int], lo: int, hi: int, pivot: int) -> tuple[int, int]:
    lt, i, gt = lo, lo, hi
    while i <= gt:
        v = a[i]
        if v < pivot:
            a[lt], a[i] = a[i], a[lt]
            lt += 1
            i += 1
        elif v > pivot:
            a[i], a[gt] = a[gt], a[i]
            gt -= 1
        else:
            i += 1
    return lt, gt


def quickselect(arr: list[int], k: int) -> int:
    """In-place 3-way Quickselect with median-of-three pivot."""
    _validate_k(len(arr), k)
    a = list(arr)
    lo, hi = 0, len(a) - 1
    while lo < hi:
        p_idx = _median_of_three_idx(a, lo, hi)
        lt, gt = _partition_3way(a, lo, hi, a[p_idx])
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k]
    return a[lo]


def _bfprt_select_inplace(a: list[int], lo: int, hi: int, k: int) -> int:
    while hi - lo >= 5:
        medians = []
        i = lo
        while i <= hi:
            end = min(i + 4, hi)
            chunk = sorted(a[i : end + 1])
            medians.append(chunk[len(chunk) // 2])
            i += 5
        pivot = _bfprt_select_inplace(medians, 0, len(medians) - 1, len(medians) // 2)
        lt, gt = _partition_3way(a, lo, hi, pivot)
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k]
    sub = sorted(a[lo : hi + 1])
    return sub[k - lo]


def bfprt_select(arr: list[int], k: int) -> int:
    """Deterministic linear-time median-of-medians (BFPRT) selection."""
    _validate_k(len(arr), k)
    a = list(arr)
    return _bfprt_select_inplace(a, 0, len(a) - 1, k)


def introselect(arr: list[int], k: int) -> int:
    """Quickselect with logarithmic depth budget falling back to BFPRT."""
    _validate_k(len(arr), k)
    a = list(arr)
    lo, hi = 0, len(a) - 1
    budget = 2 * max(1, len(a).bit_length())
    while lo < hi:
        if budget <= 0:
            return _bfprt_select_inplace(a, lo, hi, k)
        budget -= 1
        p_idx = _median_of_three_idx(a, lo, hi)
        lt, gt = _partition_3way(a, lo, hi, a[p_idx])
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k]
    return a[lo]


def _sift_down_max(h: list[int], i: int, n: int) -> None:
    v = h[i]
    while True:
        c = (i << 1) + 1
        if c >= n:
            break
        r = c + 1
        if r < n and h[r] > h[c]:
            c = r
        if h[c] <= v:
            break
        h[i] = h[c]
        i = c
    h[i] = v


def _sift_down_min(h: list[int], i: int, n: int) -> None:
    v = h[i]
    while True:
        c = (i << 1) + 1
        if c >= n:
            break
        r = c + 1
        if r < n and h[r] < h[c]:
            c = r
        if h[c] >= v:
            break
        h[i] = h[c]
        i = c
    h[i] = v


def heapselect(arr: list[int], k: int) -> int:
    """Pure-Python partial binary heapselect: O(n log min(k+1, n-k)) for fair pure-Python parity."""
    n = len(arr)
    _validate_k(n, k)
    if k <= n // 2:
        m = k + 1
        h = list(arr[:m])
        for i in range((m >> 1) - 1, -1, -1):
            _sift_down_max(h, i, m)
        top = h[0]
        for x in arr[m:]:
            if x < top:
                h[0] = x
                _sift_down_max(h, 0, m)
                top = h[0]
        return h[0]
    m = n - k
    h = list(arr[:m])
    for i in range((m >> 1) - 1, -1, -1):
        _sift_down_min(h, i, m)
    top = h[0]
    for x in arr[m:]:
        if x > top:
            h[0] = x
            _sift_down_min(h, 0, m)
            top = h[0]
    return h[0]
