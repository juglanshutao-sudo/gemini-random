"""2D 8-bit Grayscale Median Filtering (0..255) for Salt-and-Pepper Denoising.

Compares four algorithms:
1. naive_sort_median: O(H*W * k^2 log k) sorting every window
2. quickselect_median: O(H*W * k^2) expected linear selection per window
3. huang_histogram_median: O(H*W * r) Huang (1979) sliding 256-bin histogram (exact!)
4. separable_approx_median: O(H*W * r log r) 1D-horiz then 1D-vert median (fast approx!)
"""
from typing import List


def _validate(img: List[List[int]], radius: int):
    if isinstance(radius, bool) or not isinstance(radius, int) or radius < 0:
        raise ValueError("radius must be a non-negative integer")
    if not img or not img[0]:
        raise ValueError("image must be non-empty")
    w = len(img[0])
    for row in img:
        if len(row) != w:
            raise ValueError("image rows must have equal length")
        for v in row:
            if isinstance(v, bool) or not isinstance(v, int) or not (0 <= v <= 255):
                raise ValueError("pixel values must be integers in 0..255")
    return len(img), w


def _pad_edge(img: List[List[int]], r: int) -> List[List[int]]:
    h, w = len(img), len(img[0])
    padded = []
    for y in range(-r, h + r):
        yy = 0 if y < 0 else (h - 1 if y >= h else y)
        row = img[yy]
        padded.append([row[0]] * r + list(row) + [row[-1]] * r)
    return padded


def naive_sort_median(img: List[List[int]], radius: int) -> List[List[int]]:
    h, w = _validate(img, radius)
    if radius == 0:
        return [list(row) for row in img]
    pad = _pad_edge(img, radius)
    k = 2 * radius + 1
    mid = (k * k) // 2
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            vals = []
            for dy in range(k):
                vals.extend(pad[y + dy][x : x + k])
            vals.sort()
            out[y][x] = vals[mid]
    return out


def _qselect(arr: List[int], k: int) -> int:
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        a, b, c = arr[lo], arr[mid], arr[hi]
        if (a <= b <= c) or (c <= b <= a):
            piv = b
        elif (b <= a <= c) or (c <= a <= b):
            piv = a
        else:
            piv = c
        lt, i, gt = lo, lo, hi
        while i <= gt:
            if arr[i] < piv:
                arr[lt], arr[i] = arr[i], arr[lt]
                lt += 1
                i += 1
            elif arr[i] > piv:
                arr[i], arr[gt] = arr[gt], arr[i]
                gt -= 1
            else:
                i += 1
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return piv
    return arr[k]


def quickselect_median(img: List[List[int]], radius: int) -> List[List[int]]:
    h, w = _validate(img, radius)
    if radius == 0:
        return [list(row) for row in img]
    pad = _pad_edge(img, radius)
    k = 2 * radius + 1
    mid = (k * k) // 2
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            vals = []
            for dy in range(k):
                vals.extend(pad[y + dy][x : x + k])
            out[y][x] = _qselect(vals, mid)
    return out


def huang_histogram_median(img: List[List[int]], radius: int) -> List[List[int]]:
    """Huang (1979) sliding 256-bin histogram median filter: O(r) update per pixel."""
    h, w = _validate(img, radius)
    if radius == 0:
        return [list(row) for row in img]
    pad = _pad_edge(img, radius)
    k = 2 * radius + 1
    half = (k * k) // 2  # number of elements strictly before median
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        hist = [0] * 256
        for dy in range(k):
            row = pad[y + dy]
            for dx in range(k):
                hist[row[dx]] += 1
        # Find initial median and lt_med (count of elements < med)
        acc = 0
        med = 0
        for b in range(256):
            if acc + hist[b] > half:
                med = b
                break
            acc += hist[b]
        lt_med = acc
        out[y][0] = med
        for x in range(1, w):
            rem_x = x - 1
            add_x = x + k - 1
            for dy in range(k):
                row = pad[y + dy]
                v_rem = row[rem_x]
                hist[v_rem] -= 1
                if v_rem < med:
                    lt_med -= 1
                v_add = row[add_x]
                hist[v_add] += 1
                if v_add < med:
                    lt_med += 1
            # Adjust median pointer
            if lt_med > half:
                while lt_med > half:
                    med -= 1
                    lt_med -= hist[med]
            else:
                while lt_med + hist[med] <= half:
                    lt_med += hist[med]
                    med += 1
            out[y][x] = med
    return out


def separable_approx_median(img: List[List[int]], radius: int) -> List[List[int]]:
    """Separable 1D-horizontal then 1D-vertical median (fast approximation to 2D median)."""
    h, w = _validate(img, radius)
    if radius == 0:
        return [list(row) for row in img]
    k = 2 * radius + 1
    mid = radius
    horiz = [[0] * w for _ in range(h)]
    for y in range(h):
        row = img[y]
        prow = [row[0]] * radius + list(row) + [row[-1]] * radius
        for x in range(w):
            win = sorted(prow[x : x + k])
            horiz[y][x] = win[mid]
    out = [[0] * w for _ in range(h)]
    for x in range(w):
        col = [horiz[y][x] for y in range(h)]
        pcol = [col[0]] * radius + col + [col[-1]] * radius
        for y in range(h):
            win = sorted(pcol[y : y + k])
            out[y][x] = win[mid]
    return out


def mae_score(a: List[List[int]], b: List[List[int]]) -> float:
    if not a or not a[0] or len(a) != len(b) or any(len(ra) != len(a[0]) or len(rb) != len(a[0]) for ra, rb in zip(a, b)):
        raise ValueError('images must be non-empty and have matching dimensions')
    h, w = len(a), len(a[0])
    tot = 0
    for y in range(h):
        ra, rb = a[y], b[y]
        for x in range(w):
            tot += abs(ra[x] - rb[x])
    return tot / (h * w)
