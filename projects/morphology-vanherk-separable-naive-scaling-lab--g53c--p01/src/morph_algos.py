"""2D Grayscale Morphological Dilation (Flat Square Structuring Element of radius r).

Compares four exact algorithms:
1. naive_2d_dilate: O(H * W * (2r+1)^2)
2. separable_1d_dilate: O(H * W * (2r+1))
3. deque_separable_dilate: O(H * W) monotonic deque sliding max
4. vanherk_dilate: O(H * W) Van Herk / Gil-Werman prefix-suffix (~3 comps/px, O(1) in r)
"""
from collections import deque
import math
from typing import List


def _validate_grid(grid: List[List[float]], radius: int):
    if isinstance(radius, bool) or not isinstance(radius, int) or radius < 0:
        raise ValueError("radius must be a non-negative integer")
    if not grid or not grid[0]:
        raise ValueError("grid must be non-empty")
    w = len(grid[0])
    for row in grid:
        if len(row) != w:
            raise ValueError("grid rows must have equal length")
        for v in row:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError("grid values must be finite numbers")
    return len(grid), w


def naive_2d_dilate(grid: List[List[float]], radius: int) -> List[List[float]]:
    h, w = _validate_grid(grid, radius)
    if radius == 0:
        return [list(row) for row in grid]
    out = [[0.0] * w for _ in range(h)]
    for y in range(h):
        y0 = max(0, y - radius)
        y1 = min(h - 1, y + radius)
        for x in range(w):
            x0 = max(0, x - radius)
            x1 = min(w - 1, x + radius)
            best = -math.inf
            for yy in range(y0, y1 + 1):
                row = grid[yy]
                for xx in range(x0, x1 + 1):
                    v = row[xx]
                    if v > best:
                        best = v
            out[y][x] = best
    return out


def _dilate_1d_naive(arr: List[float], radius: int) -> List[float]:
    n = len(arr)
    out = [0.0] * n
    for i in range(n):
        lo = 0 if i < radius else i - radius
        hi = n - 1 if i + radius >= n else i + radius
        best = arr[lo]
        for j in range(lo + 1, hi + 1):
            if arr[j] > best:
                best = arr[j]
        out[i] = best
    return out


def _dilate_1d_deque(arr: List[float], radius: int) -> List[float]:
    n = len(arr)
    out = [0.0] * n
    dq = deque()
    # Window for index i is [max(0, i-r), min(n-1, i+r)]
    # Maintain decreasing deque over right endpoint hi = min(n-1, i+r)
    added = -1
    for i in range(n):
        hi = n - 1 if i + radius >= n else i + radius
        while added < hi:
            added += 1
            v = arr[added]
            while dq and arr[dq[-1]] <= v:
                dq.pop()
            dq.append(added)
        lo = i - radius
        while dq and dq[0] < lo:
            dq.popleft()
        out[i] = arr[dq[0]]
    return out


def _dilate_1d_vanherk(arr: List[float], radius: int) -> List[float]:
    """Van Herk / Gil-Werman prefix-suffix 1D max filter for window size k = 2*r + 1."""
    n = len(arr)
    k = 2 * radius + 1
    if k >= n:
        m = max(arr)
        return [m] * n
    # Pad both sides with -inf by radius so output i corresponds to [i, i + k - 1] in padded
    pad = [-math.inf] * radius + list(arr) + [-math.inf] * radius
    m_len = len(pad)
    # Pad tail to multiple of k for uniform block processing
    rem = m_len % k
    if rem:
        pad.extend([-math.inf] * (k - rem))
    tot = len(pad)
    prefix = [0.0] * tot
    suffix = [0.0] * tot
    for b in range(0, tot, k):
        prefix[b] = pad[b]
        for j in range(1, k):
            v = pad[b + j]
            p = prefix[b + j - 1]
            prefix[b + j] = v if v > p else p
        end = b + k - 1
        suffix[end] = pad[end]
        for j in range(k - 2, -1, -1):
            v = pad[b + j]
            s = suffix[b + j + 1]
            suffix[b + j] = v if v > s else s
    out = [0.0] * n
    for i in range(n):
        a = suffix[i]
        b = prefix[i + k - 1]
        out[i] = a if a > b else b
    return out


def _apply_separable(grid: List[List[float]], radius: int, fn_1d) -> List[List[float]]:
    h, w = _validate_grid(grid, radius)
    if radius == 0:
        return [list(row) for row in grid]
    horiz = [fn_1d(row, radius) for row in grid]
    out = [[0.0] * w for _ in range(h)]
    for x in range(w):
        col = [horiz[y][x] for y in range(h)]
        dcol = fn_1d(col, radius)
        for y in range(h):
            out[y][x] = dcol[y]
    return out


def separable_1d_dilate(grid: List[List[float]], radius: int) -> List[List[float]]:
    return _apply_separable(grid, radius, _dilate_1d_naive)


def deque_separable_dilate(grid: List[List[float]], radius: int) -> List[List[float]]:
    return _apply_separable(grid, radius, _dilate_1d_deque)


def vanherk_dilate(grid: List[List[float]], radius: int) -> List[List[float]]:
    return _apply_separable(grid, radius, _dilate_1d_vanherk)
