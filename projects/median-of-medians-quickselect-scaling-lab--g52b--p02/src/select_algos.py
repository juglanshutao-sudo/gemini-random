"""Order-statistics selection: Sort-and-Index, Lomuto Quickselect, Median-of-3 Quickselect, BFPRT Median-of-Medians."""


def _validate(arr: list, k: int) -> list:
    if not arr:
        raise ValueError("Input array must be non-empty")
    if isinstance(k, bool) or not isinstance(k, int) or not (0 <= k < len(arr)):
        raise ValueError("k out of range")
    return list(arr)


def select_sort(arr: list, k: int) -> tuple[float, int]:
    a = _validate(arr, k)
    a.sort()
    return a[k], len(a)


def select_quickselect_last(arr: list, k: int) -> tuple[float, int]:
    a = _validate(arr, k)
    lo, hi = 0, len(a) - 1
    comps = 0
    while lo <= hi:
        pivot = a[hi]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            comps += 1
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k], comps
    return a[k], comps


def select_quickselect_med3(arr: list, k: int) -> tuple[float, int]:
    a = _validate(arr, k)
    lo, hi = 0, len(a) - 1
    comps = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] < a[lo]:
            a[lo], a[mid] = a[mid], a[lo]
        if a[hi] < a[lo]:
            a[lo], a[hi] = a[hi], a[lo]
        if a[hi] < a[mid]:
            a[mid], a[hi] = a[hi], a[mid]
        pivot = a[mid]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            comps += 1
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return a[k], comps
    return a[k], comps


def _bfprt(a: list, k: int, comps: list[int]) -> float:
    while len(a) > 10:
        medians = []
        for i in range(0, len(a), 5):
            chunk = a[i:i + 5]
            chunk.sort()
            comps[0] += len(chunk)
            medians.append(chunk[len(chunk) // 2])
        pivot = _bfprt(medians, len(medians) // 2, comps)
        lows, highs, pivots = [], [], []
        for x in a:
            comps[0] += 1
            if x < pivot:
                lows.append(x)
            elif x > pivot:
                highs.append(x)
            else:
                pivots.append(x)
        if k < len(lows):
            a = lows
        elif k < len(lows) + len(pivots):
            return pivot
        else:
            k -= len(lows) + len(pivots)
            a = highs
    a.sort()
    comps[0] += len(a)
    return a[k]


def select_bfprt(arr: list, k: int) -> tuple[float, int]:
    a = _validate(arr, k)
    comps = [0]
    val = _bfprt(a, k, comps)
    return val, comps[0]
