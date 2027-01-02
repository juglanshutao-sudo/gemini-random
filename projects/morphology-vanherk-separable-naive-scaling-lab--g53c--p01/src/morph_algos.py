"""2D Grayscale Morphological Dilation (Flat Square Structuring Element of radius r)."""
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
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError("grid values must be finite numbers")
            try:
                if not math.isfinite(v):
                    raise ValueError("grid values must be finite numbers")
            except OverflowError as exc:
                raise ValueError("grid integer exceeds float64 range") from exc
    return len(grid), w


def _naive_2d_core(grid: List[List[float]], radius: int) -> List[List[float]]:
    h, w = len(grid), len(grid[0])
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


def naive_2d_dilate(grid: List[List[float]], radius: int) -> List[List[float]]:
    _validate_grid(grid, radius)
    return _naive_2d_core(grid, radius)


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
    if radius >= n - 1:
        m = max(arr)
        return [m] * n
    k = 2 * radius + 1
    pad = [-math.inf] * radius + list(arr) + [-math.inf] * radius
    m_len = len(pad)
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


def _apply_separable_core(grid: List[List[float]], radius: int, fn_1d) -> List[List[float]]:
    h, w = len(grid), len(grid[0])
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
    _validate_grid(grid, radius)
    return _apply_separable_core(grid, radius, _dilate_1d_naive)


def deque_separable_dilate(grid: List[List[float]], radius: int) -> List[List[float]]:
    _validate_grid(grid, radius)
    return _apply_separable_core(grid, radius, _dilate_1d_deque)


def vanherk_dilate(grid: List[List[float]], radius: int) -> List[List[float]]:
    _validate_grid(grid, radius)
    return _apply_separable_core(grid, radius, _dilate_1d_vanherk)
