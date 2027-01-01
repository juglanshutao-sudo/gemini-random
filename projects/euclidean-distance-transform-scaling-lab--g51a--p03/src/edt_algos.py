"""2D Euclidean Distance Transform (EDT): Felzenszwalb-Huttenlocher Exact O(N), Danielsson 4SED, Chamfer 3-4, Brute-Force."""

from __future__ import annotations
import math
from typing import Sequence

INF = 1e20


def _validate_mask(mask: Sequence[Sequence[int]]) -> tuple[int, int]:
    if not mask or not mask[0]:
        raise ValueError("Mask must be non-empty 2D grid.")
    h = len(mask)
    w = len(mask[0])
    for row in mask:
        if len(row) != w:
            raise ValueError("Mask rows must have equal length.")
    return h, w


def _edt_1d(f: list[float]) -> list[float]:
    """Felzenszwalb & Huttenlocher (2012) exact 1D squared distance transform in O(n)."""
    n = len(f)
    v = [0] * n
    z = [0.0] * (n + 1)
    k = 0
    v[0] = 0
    z[0] = -INF
    z[1] = INF
    for q in range(1, n):
        fq = f[q]
        if fq >= INF * 0.5:
            continue
        while True:
            r = v[k]
            fr = f[r]
            if fr >= INF * 0.5:
                s = -INF
            else:
                s = ((fq + q * q) - (fr + r * r)) / (2.0 * (q - r))
            if s <= z[k]:
                k -= 1
                if k < 0:
                    k = 0
                    break
            else:
                break
        if f[v[k]] >= INF * 0.5:
            v[k] = q
            z[k] = -INF
            z[k + 1] = INF
        else:
            k += 1
            v[k] = q
            z[k] = s
            z[k + 1] = INF
    out = [INF] * n
    if f[v[0]] >= INF * 0.5:
        return out
    k = 0
    for q in range(n):
        while z[k + 1] < q:
            k += 1
        d = q - v[k]
        out[q] = d * d + f[v[k]]
    return out


def edt_felzenszwalb(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    """Exact 2D Euclidean Distance Transform in O(H*W). Feature pixels are mask[r][c] == 1."""
    h, w = _validate_mask(mask)
    grid = [[0.0 if mask[r][c] else INF for c in range(w)] for r in range(h)]
    # 1D along columns
    for c in range(w):
        col = [grid[r][c] for r in range(h)]
        res = _edt_1d(col)
        for r in range(h):
            grid[r][c] = res[r]
    # 1D along rows + sqrt
    out = []
    for r in range(h):
        res = _edt_1d(grid[r])
        out.append([math.sqrt(x) if x < INF * 0.5 else math.inf for x in res])
    return out


def edt_danielsson_4sed(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    """Danielsson 4-point Sequential Euclidean Distance Mapping (4SED) in O(H*W)."""
    h, w = _validate_mask(mask)
    BIG = h + w + 5
    dx = [[0 if mask[r][c] else BIG for c in range(w)] for r in range(h)]
    dy = [[0 if mask[r][c] else BIG for c in range(w)] for r in range(h)]

    def relax(r: int, c: int, nr: int, nc: int, ox: int, oy: int) -> None:
        if 0 <= nr < h and 0 <= nc < w:
            cx = dx[nr][nc] + ox
            cy = dy[nr][nc] + oy
            if cx * cx + cy * cy < dx[r][c] * dx[r][c] + dy[r][c] * dy[r][c]:
                dx[r][c] = cx
                dy[r][c] = cy

    # Pass 1: top-to-bottom
    for r in range(h):
        for c in range(w):
            relax(r, c, r - 1, c, 0, 1)
        for c in range(w):
            relax(r, c, r, c - 1, 1, 0)
        for c in range(w - 1, -1, -1):
            relax(r, c, r, c + 1, 1, 0)
    # Pass 2: bottom-to-top
    for r in range(h - 1, -1, -1):
        for c in range(w):
            relax(r, c, r + 1, c, 0, 1)
        for c in range(w):
            relax(r, c, r, c - 1, 1, 0)
        for c in range(w - 1, -1, -1):
            relax(r, c, r, c + 1, 1, 0)

    out = []
    for r in range(h):
        row = []
        for c in range(w):
            if dx[r][c] >= BIG:
                row.append(math.inf)
            else:
                row.append(math.hypot(dx[r][c], dy[r][c]))
        out.append(row)
    return out


def edt_chamfer_3_4(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    """Fast Chamfer 3-4 integer-weighted 2-pass approximate distance transform (scaled by 1/3)."""
    h, w = _validate_mask(mask)
    BIG = (h + w + 5) * 4
    d = [[0 if mask[r][c] else BIG for c in range(w)] for r in range(h)]
    # Forward pass
    for r in range(h):
        dr = d[r]
        for c in range(w):
            v = dr[c]
            if r > 0:
                v = min(v, d[r - 1][c] + 3)
                if c > 0:
                    v = min(v, d[r - 1][c - 1] + 4)
                if c + 1 < w:
                    v = min(v, d[r - 1][c + 1] + 4)
            if c > 0:
                v = min(v, dr[c - 1] + 3)
            dr[c] = v
    # Backward pass
    for r in range(h - 1, -1, -1):
        dr = d[r]
        for c in range(w - 1, -1, -1):
            v = dr[c]
            if r + 1 < h:
                v = min(v, d[r + 1][c] + 3)
                if c > 0:
                    v = min(v, d[r + 1][c - 1] + 4)
                if c + 1 < w:
                    v = min(v, d[r + 1][c + 1] + 4)
            if c + 1 < w:
                v = min(v, dr[c + 1] + 3)
            dr[c] = v
    return [[(v / 3.0) if v < BIG else math.inf for v in row] for row in d]


def edt_brute_force(mask: Sequence[Sequence[int]]) -> list[list[float]]:
    """Exact O(H*W*|S|) reference EDT."""
    h, w = _validate_mask(mask)
    seeds = [(r, c) for r in range(h) for c in range(w) if mask[r][c]]
    if not seeds:
        return [[math.inf] * w for _ in range(h)]
    out = []
    for r in range(h):
        row = []
        for c in range(w):
            best = INF
            for sr, sc in seeds:
                d2 = (r - sr) * (r - sr) + (c - sc) * (c - sc)
                if d2 < best:
                    best = d2
            row.append(math.sqrt(best))
        out.append(row)
    return out
