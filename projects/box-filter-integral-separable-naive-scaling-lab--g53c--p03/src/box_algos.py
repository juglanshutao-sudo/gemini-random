"""2D Box Blur: Naive vs Separable vs Sliding-Window Separable vs Integral Image (SAT).

Highlights both O(1)-in-radius speedups AND catastrophic cancellation / precision drift
when using float64 Summed-Area Tables on high-offset signals!
"""
import math
from typing import List


def _validate(grid: List[List[float]], radius: int):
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


def naive_2d_box(grid: List[List[float]], radius: int) -> List[List[float]]:
    h, w = _validate(grid, radius)
    if radius == 0:
        return [[float(v) for v in row] for row in grid]
    out = [[0.0] * w for _ in range(h)]
    for y in range(h):
        y0 = max(0, y - radius)
        y1 = min(h - 1, y + radius)
        for x in range(w):
            x0 = max(0, x - radius)
            x1 = min(w - 1, x + radius)
            s = 0.0
            for yy in range(y0, y1 + 1):
                row = grid[yy]
                for xx in range(x0, x1 + 1):
                    s += row[xx]
            out[y][x] = s / ((y1 - y0 + 1) * (x1 - x0 + 1))
    return out


def separable_1d_box(grid: List[List[float]], radius: int) -> List[List[float]]:
    h, w = _validate(grid, radius)
    if radius == 0:
        return [[float(v) for v in row] for row in grid]
    horiz = [[0.0] * w for _ in range(h)]
    for y in range(h):
        row = grid[y]
        for x in range(w):
            x0 = max(0, x - radius)
            x1 = min(w - 1, x + radius)
            horiz[y][x] = sum(row[x0 : x1 + 1]) / (x1 - x0 + 1)
    out = [[0.0] * w for _ in range(h)]
    for x in range(w):
        for y in range(h):
            y0 = max(0, y - radius)
            y1 = min(h - 1, y + radius)
            s = 0.0
            for yy in range(y0, y1 + 1):
                s += horiz[yy][x]
            out[y][x] = s / (y1 - y0 + 1)
    return out


def sliding_separable_box(grid: List[List[float]], radius: int) -> List[List[float]]:
    """O(H*W) sliding-window separable box filter (avoids full 2D prefix accumulation)."""
    h, w = _validate(grid, radius)
    if radius == 0:
        return [[float(v) for v in row] for row in grid]
    horiz = [[0.0] * w for _ in range(h)]
    for y in range(h):
        row = grid[y]
        hi0 = min(w - 1, radius)
        acc = sum(row[0 : hi0 + 1])
        horiz[y][0] = acc / (hi0 + 1)
        for x in range(1, w):
            if x + radius < w:
                acc += row[x + radius]
            if x - radius - 1 >= 0:
                acc -= row[x - radius - 1]
            x0 = max(0, x - radius)
            x1 = min(w - 1, x + radius)
            horiz[y][x] = acc / (x1 - x0 + 1)
    out = [[0.0] * w for _ in range(h)]
    for x in range(w):
        col = [horiz[y][x] for y in range(h)]
        hi0 = min(h - 1, radius)
        acc = sum(col[0 : hi0 + 1])
        out[0][x] = acc / (hi0 + 1)
        for y in range(1, h):
            if y + radius < h:
                acc += col[y + radius]
            if y - radius - 1 >= 0:
                acc -= col[y - radius - 1]
            y0 = max(0, y - radius)
            y1 = min(h - 1, y + radius)
            out[y][x] = acc / (y1 - y0 + 1)
    return out


def integral_image_box(grid: List[List[float]], radius: int) -> List[List[float]]:
    """O(H*W) Summed-Area Table (Integral Image) box filter."""
    h, w = _validate(grid, radius)
    if radius == 0:
        return [[float(v) for v in row] for row in grid]
    sat = [[0.0] * (w + 1) for _ in range(h + 1)]
    for y in range(h):
        row = grid[y]
        prev = sat[y]
        curr = sat[y + 1]
        row_sum = 0.0
        for x in range(w):
            row_sum += row[x]
            curr[x + 1] = prev[x + 1] + row_sum
    out = [[0.0] * w for _ in range(h)]
    for y in range(h):
        y0 = max(0, y - radius)
        y1 = min(h - 1, y + radius)
        r0 = sat[y0]
        r1 = sat[y1 + 1]
        dy = y1 - y0 + 1
        for x in range(w):
            x0 = max(0, x - radius)
            x1 = min(w - 1, x + radius)
            s = r1[x1 + 1] - r0[x1 + 1] - r1[x0] + r0[x0]
            out[y][x] = s / (dy * (x1 - x0 + 1))
    return out


def exact_fsum_2d_box(grid: List[List[float]], radius: int) -> List[List[float]]:
    """High-precision math.fsum reference 2D box filter."""
    h, w = _validate(grid, radius)
    if radius == 0:
        return [[float(v) for v in row] for row in grid]
    out = [[0.0] * w for _ in range(h)]
    for y in range(h):
        y0 = max(0, y - radius)
        y1 = min(h - 1, y + radius)
        for x in range(w):
            x0 = max(0, x - radius)
            x1 = min(w - 1, x + radius)
            vals = [grid[yy][xx] for yy in range(y0, y1 + 1) for xx in range(x0, x1 + 1)]
            out[y][x] = math.fsum(vals) / len(vals)
    return out
